package useful

import (
	"net/http"
	"strings"

	"github.com/dlgrv/HowToLiveBetter/api/internal/authz"
	"github.com/dlgrv/HowToLiveBetter/api/internal/ratelimit"
	"github.com/pocketbase/pocketbase/core"
	"github.com/pocketbase/pocketbase/tools/router"
)

type Handlers struct {
	Svc Service
	Az  authz.Resolver

	VoteLimiter *ratelimit.Limiter
}

func Register(g *router.RouterGroup[*core.RequestEvent], h Handlers) {
	g.GET("/useful/mine", h.Mine)
	g.GET("/useful", h.Get)
	g.POST("/useful", h.Post)
}

func (h Handlers) Mine(e *core.RequestEvent) error {
	owner, err := h.Az.Resolve(e)
	if err != nil {
		return e.UnauthorizedError("credential required", nil)
	}
	if owner.Kind != authz.KindUser {
		return e.UnauthorizedError("sign-in required", nil)
	}
	items, err := h.Svc.ListMine(owner)
	if err != nil {
		return e.InternalServerError("list failed", err)
	}
	out := make([]map[string]any, 0, len(items))
	for _, it := range items {
		out = append(out, map[string]any{"entryId": it.EntryID, "vote": it.Vote})
	}
	return e.JSON(http.StatusOK, map[string]any{"items": out})
}

func (h Handlers) Get(e *core.RequestEvent) error {
	ids := e.Request.URL.Query().Get("entryIds")
	if ids == "" {
		ids = e.Request.URL.Query().Get("entryId")
	}
	parts := splitIDs(ids)
	if len(parts) == 0 {
		return e.BadRequestError("entryId or entryIds required", nil)
	}
	if len(parts) > 200 {
		return e.BadRequestError("too many entryIds, max 200", nil)
	}
	owner, ok := h.Az.ResolveOptional(e)

	credOK := ok && (owner.Kind == authz.KindUser || owner.Kind == authz.KindGuest)
	tallies, err := h.Svc.Tallies(parts)
	if err != nil {
		return e.InternalServerError("count failed", err)
	}
	items := make([]map[string]any, 0, len(parts))
	for _, id := range parts {
		t := tallies[id]
		item := map[string]any{
			"entryId":  id,
			"likes":    t.Likes,
			"dislikes": t.Dislikes,
		}
		if credOK {
			v, err := h.Svc.Get(owner, id)
			if err == nil {
				item["vote"] = v.Vote
			}
		}
		items = append(items, item)
	}
	return e.JSON(http.StatusOK, map[string]any{"items": items})
}

func (h Handlers) Post(e *core.RequestEvent) error {
	owner, err := h.Az.Resolve(e)
	if err != nil {
		return e.UnauthorizedError("credential required", nil)
	}

	var body struct {
		EntryID string  `json:"entryId"`
		Vote    *string `json:"vote"`
	}
	if err := e.BindBody(&body); err != nil || body.EntryID == "" || body.Vote == nil || !ValidVote(*body.Vote) {
		return e.BadRequestError("entryId and vote (like|dislike|\"\") required", nil)
	}
	if h.VoteLimiter != nil && !h.VoteLimiter.Allow(string(owner.Kind)+":"+owner.ID) {
		return router.NewTooManyRequestsError("too many votes, slow down", nil)
	}
	res, err := h.Svc.Toggle(owner, body.EntryID, *body.Vote)
	if err != nil {
		return e.InternalServerError("vote failed", err)
	}
	return e.JSON(http.StatusOK, res)
}

func splitIDs(s string) []string {
	var out []string
	for _, p := range strings.Split(s, ",") {
		p = strings.TrimSpace(p)
		if p != "" {
			out = append(out, p)
		}
	}
	return out
}
