package guest

import (
	"net/http"
	"strings"
	"time"

	"github.com/dlgrv/HowToLiveBetter/api/internal/authz"
	"github.com/dlgrv/HowToLiveBetter/api/internal/pow"
	"github.com/dlgrv/HowToLiveBetter/api/internal/ratelimit"
	"github.com/pocketbase/pocketbase/apis"
	"github.com/pocketbase/pocketbase/core"
	"github.com/pocketbase/pocketbase/tools/router"
)

const (
	PowBits               = 16
	PowChallengeTTL       = pow.ChallengeTTL
	MintPerIPPerHour      = 10
	ChallengePerIPPerMin  = 30
	ClaimsPerOwnerPerHour = 5
)

type Handlers struct {
	Svc Service
	Az  authz.Resolver
	// Challenges, MintLimiter and ChalLimiter form one PoW guard: either all
	// three are set or none. Register panics on a partial configuration.
	Challenges    *ChallengeStore
	MintLimiter   *ratelimit.Limiter
	ChalLimiter   *ratelimit.Limiter
	ClaimsLimiter *ratelimit.Limiter
}

func Register(g *router.RouterGroup[*core.RequestEvent], h Handlers) {
	if (h.Challenges != nil) != (h.MintLimiter != nil) || (h.Challenges != nil) != (h.ChalLimiter != nil) {
		panic("guest: partial pow guard: set Challenges, MintLimiter and ChalLimiter together")
	}
	g.GET("/guest/challenge", h.challenge)
	g.POST("/guest/session", h.createSession)
	g.POST("/guest/claim-code", h.createClaimCode)
	g.POST("/guest/claim", h.claim)
}

func (h Handlers) challenge(e *core.RequestEvent) error {
	if h.Challenges == nil {
		return e.BadRequestError("pow disabled", nil)
	}
	if !h.ChalLimiter.Allow(e.RealIP()) {
		return apis.NewApiError(http.StatusTooManyRequests, "too many challenges, retry later", nil)
	}
	id := pow.Issue()
	h.Challenges.Put(id)
	return e.JSON(http.StatusOK, map[string]any{
		"challenge": id,
		"bits":      PowBits,
	})
}

func (h Handlers) createSession(e *core.RequestEvent) error {
	var body struct {
		Challenge string `json:"challenge"`
		Nonce     string `json:"nonce"`
	}
	if err := e.BindBody(&body); err != nil {
		return e.BadRequestError("invalid body", err)
	}
	if h.Challenges != nil {
		if !h.MintLimiter.Allow(e.RealIP()) {
			return apis.NewApiError(http.StatusTooManyRequests, "too many sessions, retry later", nil)
		}
		body.Challenge = strings.TrimSpace(body.Challenge)
		if body.Challenge == "" || body.Nonce == "" {
			return e.BadRequestError("pow challenge required", nil)
		}
		if err := pow.Verify(body.Challenge, body.Nonce, PowBits); err != nil {
			return apis.NewApiError(http.StatusForbidden, "pow failed", nil)
		}
		if !h.Challenges.Consume(body.Challenge) {
			return apis.NewApiError(http.StatusForbidden, "pow challenge unknown or reused", nil)
		}
	}
	token, exp, err := h.Svc.CreateSession()
	if err != nil {
		return e.InternalServerError("failed to create guest session", err)
	}
	return e.JSON(http.StatusOK, map[string]any{
		"token":     token,
		"expiresAt": exp.UTC().Format(time.RFC3339),
	})
}

func (h Handlers) createClaimCode(e *core.RequestEvent) error {
	owner, err := h.Az.Resolve(e)
	if err != nil || owner.Kind != authz.KindGuest {
		return e.UnauthorizedError("guest credential required", nil)
	}
	if h.ClaimsLimiter != nil && !h.ClaimsLimiter.Allow(string(owner.Kind)+":"+owner.ID) {
		return apis.NewApiError(http.StatusTooManyRequests, "too many claim codes, retry later", nil)
	}
	code, exp, err := h.Svc.CreateClaimCode(owner.ID)
	if err != nil {
		return e.InternalServerError("failed to create claim code", err)
	}
	return e.JSON(http.StatusOK, map[string]any{
		"code":      code,
		"expiresAt": exp.UTC().Format(time.RFC3339),
	})
}

func (h Handlers) claim(e *core.RequestEvent) error {
	var body struct {
		Code string `json:"code"`
	}
	if err := e.BindBody(&body); err != nil || body.Code == "" {
		return e.BadRequestError("code is required", nil)
	}
	token, exp, err := h.Svc.Claim(body.Code)
	if err != nil {
		return apis.NewApiError(http.StatusUnauthorized, err.Error(), nil)
	}
	return e.JSON(http.StatusOK, map[string]any{
		"token":     token,
		"expiresAt": exp.UTC().Format(time.RFC3339),
	})
}
