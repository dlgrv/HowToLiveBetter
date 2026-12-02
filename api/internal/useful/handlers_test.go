package useful_test

import (
	"bytes"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/dlgrv/HowToLiveBetter/api/internal/ratelimit"

	"github.com/dlgrv/HowToLiveBetter/api/internal/authz"
	"github.com/dlgrv/HowToLiveBetter/api/internal/testutil"
	"github.com/dlgrv/HowToLiveBetter/api/internal/useful"
	"github.com/pocketbase/pocketbase/core"
	"github.com/pocketbase/pocketbase/tools/router"
)

func usefulHandlers(app core.App) useful.Handlers {
	return useful.Handlers{
		Svc: useful.Service{App: app, Salt: "test-salt"},
		Az:  authz.Resolver{App: app},
	}
}

func newUsefulEvent(app core.App, method, target string, body []byte) (*core.RequestEvent, *httptest.ResponseRecorder) {
	rec := httptest.NewRecorder()
	req := httptest.NewRequest(method, target, bytes.NewReader(body))
	if body != nil {
		req.Header.Set("Content-Type", "application/json")
	}
	e := &core.RequestEvent{App: app}
	e.Request = req
	e.Response = rec
	return e, rec
}

func apiStatus(err error) int {
	if err == nil {
		return http.StatusOK
	}
	var ae *router.ApiError
	if ok := asAPIError(err, &ae); ok {
		return ae.Status
	}
	return 0
}

func asAPIError(err error, out **router.ApiError) bool {
	var ae *router.ApiError
	if !errors.As(err, &ae) {
		return false
	}
	*out = ae
	return true
}

func TestPostGuestVoteAllowed(t *testing.T) {
	app := testutil.NewApp(t)
	token, gOwner := testutil.MakeGuest(t, app)
	h := usefulHandlers(app)
	body, _ := json.Marshal(map[string]any{"entryId": "e1", "vote": useful.VoteLike})
	e, rec := newUsefulEvent(app, http.MethodPost, "/useful", body)
	e.Request.Header.Set(authz.HeaderSync, token)
	if err := h.Post(e); err != nil {
		t.Fatal(err)
	}
	var res useful.VoteResult
	if err := json.Unmarshal(rec.Body.Bytes(), &res); err != nil {
		t.Fatal(err)
	}
	if res.Vote != useful.VoteLike || res.Likes != 1 {
		t.Fatalf("%+v", res)
	}

	e2, rec2 := newUsefulEvent(app, http.MethodGet, "/useful?entryIds=e1", nil)
	e2.Request.Header.Set(authz.HeaderSync, token)
	if err := h.Get(e2); err != nil {
		t.Fatal(err)
	}
	var out struct {
		Items []map[string]any `json:"items"`
	}
	if err := json.Unmarshal(rec2.Body.Bytes(), &out); err != nil {
		t.Fatal(err)
	}
	if out.Items[0]["vote"] != useful.VoteLike {
		t.Fatalf("guest GET must include own vote: %+v", out.Items[0])
	}
	_ = gOwner
}

func TestPostGuestRateLimited(t *testing.T) {
	app := testutil.NewApp(t)
	token, _ := testutil.MakeGuest(t, app)
	h := usefulHandlers(app)
	h.VoteLimiter = ratelimit.New(2, time.Minute)
	var last int
	for i := 0; i < 3; i++ {
		body, _ := json.Marshal(map[string]any{"entryId": "e" + string(rune('a'+i)), "vote": useful.VoteLike})
		e, _ := newUsefulEvent(app, http.MethodPost, "/useful", body)
		e.Request.Header.Set(authz.HeaderSync, token)
		last = apiStatus(h.Post(e))
	}
	if last != http.StatusTooManyRequests {
		t.Fatalf("want 429 got %d", last)
	}
}

func TestPostAnonymousUnauthorized(t *testing.T) {
	app := testutil.NewApp(t)
	h := usefulHandlers(app)
	body, _ := json.Marshal(map[string]any{"entryId": "e1", "vote": useful.VoteLike})
	e, _ := newUsefulEvent(app, http.MethodPost, "/useful", body)
	err := h.Post(e)
	if apiStatus(err) != http.StatusUnauthorized {
		t.Fatalf("want 401 got %v (%v)", apiStatus(err), err)
	}
}

func TestPostUserOK(t *testing.T) {
	app := testutil.NewApp(t)
	user := testutil.MakeUser(t, app, "voter@example.com")
	h := usefulHandlers(app)
	body, _ := json.Marshal(map[string]any{"entryId": "e1", "vote": useful.VoteLike})
	e, rec := newUsefulEvent(app, http.MethodPost, "/useful", body)
	e.Auth = user
	err := h.Post(e)
	if err != nil {
		t.Fatal(err)
	}
	if rec.Code != http.StatusOK {
		t.Fatalf("status %d body %s", rec.Code, rec.Body.String())
	}
	var res useful.VoteResult
	if err := json.Unmarshal(rec.Body.Bytes(), &res); err != nil {
		t.Fatal(err)
	}
	if res.Vote != useful.VoteLike || res.Likes != 1 || res.Dislikes != 0 {
		t.Fatalf("%+v", res)
	}
}

func TestPostInvalidVoteRejected(t *testing.T) {
	app := testutil.NewApp(t)
	user := testutil.MakeUser(t, app, "badvote@example.com")
	h := usefulHandlers(app)
	body, _ := json.Marshal(map[string]any{"entryId": "e1", "vote": "meh"})
	e, _ := newUsefulEvent(app, http.MethodPost, "/useful", body)
	e.Auth = user
	if apiStatus(h.Post(e)) != http.StatusBadRequest {
		t.Fatalf("want 400 got %v", apiStatus(h.Post(e)))
	}
}

func TestPostClearVote(t *testing.T) {
	app := testutil.NewApp(t)
	user := testutil.MakeUser(t, app, "clear@example.com")
	owner := authz.Owner{Kind: authz.KindUser, ID: user.Id}
	svc := useful.Service{App: app, Salt: "test-salt"}
	if _, err := svc.Toggle(owner, "e1", useful.VoteLike); err != nil {
		t.Fatal(err)
	}

	h := usefulHandlers(app)
	body, _ := json.Marshal(map[string]any{"entryId": "e1", "vote": ""})
	e, rec := newUsefulEvent(app, http.MethodPost, "/useful", body)
	e.Auth = user
	if err := h.Post(e); err != nil {
		t.Fatal(err)
	}
	var res useful.VoteResult
	if err := json.Unmarshal(rec.Body.Bytes(), &res); err != nil {
		t.Fatal(err)
	}
	if res.Vote != "" || res.Likes != 0 || res.Dislikes != 0 {
		t.Fatalf("clear must reset: %+v", res)
	}
}

func TestGetAnonymousCountsOnly(t *testing.T) {
	app := testutil.NewApp(t)
	user := testutil.MakeUser(t, app, "anon-get@example.com")
	svc := useful.Service{App: app, Salt: "test-salt"}
	if _, err := svc.Toggle(authz.Owner{Kind: authz.KindUser, ID: user.Id}, "e1", useful.VoteLike); err != nil {
		t.Fatal(err)
	}

	h := usefulHandlers(app)
	e, rec := newUsefulEvent(app, http.MethodGet, "/useful?entryIds=e1", nil)
	if err := h.Get(e); err != nil {
		t.Fatal(err)
	}
	var out struct {
		Items []map[string]any `json:"items"`
	}
	if err := json.Unmarshal(rec.Body.Bytes(), &out); err != nil {
		t.Fatal(err)
	}
	if len(out.Items) != 1 {
		t.Fatalf("%+v", out)
	}
	if out.Items[0]["likes"] != float64(1) || out.Items[0]["dislikes"] != float64(0) {
		t.Fatalf("tally %+v", out.Items[0])
	}
	if _, has := out.Items[0]["vote"]; has {
		t.Fatalf("anonymous GET must omit vote: %+v", out.Items[0])
	}
}

func TestGetGuestIncludesVote(t *testing.T) {
	app := testutil.NewApp(t)
	token, gOwner := testutil.MakeGuest(t, app)
	svc := useful.Service{App: app, Salt: "test-salt"}
	if _, err := svc.Toggle(gOwner, "e1", useful.VoteLike); err != nil {
		t.Fatal(err)
	}

	h := usefulHandlers(app)
	e, rec := newUsefulEvent(app, http.MethodGet, "/useful?entryIds=e1", nil)
	e.Request.Header.Set(authz.HeaderSync, token)
	if err := h.Get(e); err != nil {
		t.Fatal(err)
	}
	var out struct {
		Items []map[string]any `json:"items"`
	}
	if err := json.Unmarshal(rec.Body.Bytes(), &out); err != nil {
		t.Fatal(err)
	}
	if out.Items[0]["vote"] != useful.VoteLike {
		t.Fatalf("guest GET must include own vote: %+v", out.Items[0])
	}
}

func TestGetUserIncludesVote(t *testing.T) {
	app := testutil.NewApp(t)
	user := testutil.MakeUser(t, app, "user-get@example.com")
	svc := useful.Service{App: app, Salt: "test-salt"}
	owner := authz.Owner{Kind: authz.KindUser, ID: user.Id}
	if _, err := svc.Toggle(owner, "e1", useful.VoteLike); err != nil {
		t.Fatal(err)
	}
	if _, err := svc.Toggle(owner, "e2", useful.VoteDislike); err != nil {
		t.Fatal(err)
	}

	h := usefulHandlers(app)
	e, rec := newUsefulEvent(app, http.MethodGet, "/useful?entryIds=e1,e2", nil)
	e.Auth = user
	if err := h.Get(e); err != nil {
		t.Fatal(err)
	}
	var out struct {
		Items []struct {
			EntryID  string `json:"entryId"`
			Vote     string `json:"vote"`
			Likes    int    `json:"likes"`
			Dislikes int    `json:"dislikes"`
		} `json:"items"`
	}
	if err := json.Unmarshal(rec.Body.Bytes(), &out); err != nil {
		t.Fatal(err)
	}
	if len(out.Items) != 2 {
		t.Fatalf("%+v", out.Items)
	}
	if out.Items[0].Vote != useful.VoteLike || out.Items[0].Likes != 1 || out.Items[0].Dislikes != 0 {
		t.Fatalf("%+v", out.Items[0])
	}
	if out.Items[1].Vote != useful.VoteDislike || out.Items[1].Likes != 0 || out.Items[1].Dislikes != 1 {
		t.Fatalf("%+v", out.Items[1])
	}
}

func TestMineGuestUnauthorized(t *testing.T) {
	app := testutil.NewApp(t)
	token, _ := testutil.MakeGuest(t, app)
	h := usefulHandlers(app)
	e, _ := newUsefulEvent(app, http.MethodGet, "/useful/mine", nil)
	e.Request.Header.Set(authz.HeaderSync, token)
	err := h.Mine(e)
	if apiStatus(err) != http.StatusUnauthorized {
		t.Fatalf("want 401 got %v (%v)", apiStatus(err), err)
	}
}

func TestMineUserListsVotesSorted(t *testing.T) {
	app := testutil.NewApp(t)
	user := testutil.MakeUser(t, app, "mine@example.com")
	owner := authz.Owner{Kind: authz.KindUser, ID: user.Id}
	svc := useful.Service{App: app, Salt: "test-salt"}
	_, _ = svc.Toggle(owner, "2-1", useful.VoteLike)
	_, _ = svc.Toggle(owner, "1-3", useful.VoteLike)
	_, _ = svc.Toggle(owner, "1-2", useful.VoteDislike)
	_, _ = svc.Toggle(owner, "0-9", useful.VoteLike)
	_, _ = svc.Toggle(owner, "0-9", "")

	h := usefulHandlers(app)
	e, rec := newUsefulEvent(app, http.MethodGet, "/useful/mine", nil)
	e.Auth = user
	if err := h.Mine(e); err != nil {
		t.Fatal(err)
	}
	var out struct {
		Items []struct {
			EntryID string `json:"entryId"`
			Vote    string `json:"vote"`
		} `json:"items"`
	}
	if err := json.Unmarshal(rec.Body.Bytes(), &out); err != nil {
		t.Fatal(err)
	}
	if len(out.Items) != 3 {
		t.Fatalf("want 3 got %+v", out.Items)
	}
	if out.Items[0].EntryID != "1-2" || out.Items[0].Vote != useful.VoteDislike {
		t.Fatalf("%+v", out.Items[0])
	}
	if out.Items[1].EntryID != "1-3" || out.Items[2].EntryID != "2-1" {
		t.Fatalf("want sorted [1-2, 1-3, 2-1] got %+v", out.Items)
	}
}
