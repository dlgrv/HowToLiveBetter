package useful

import (
	"crypto/sha256"
	"database/sql"
	"encoding/hex"
	"errors"
	"fmt"
	"strconv"
	"strings"

	"github.com/pocketbase/dbx"

	"github.com/dlgrv/HowToLiveBetter/api/internal/authz"
	"github.com/pocketbase/pocketbase/core"
)

const (
	VoteLike    = "like"
	VoteDislike = "dislike"

	VotesPerOwnerPerMin = 30
)

type Service struct {
	App  core.App
	Salt string
}

type Tally struct {
	Likes    int `json:"likes"`
	Dislikes int `json:"dislikes"`
}

type VoteResult struct {
	EntryID  string `json:"entryId"`
	Vote     string `json:"vote"`
	Likes    int    `json:"likes"`
	Dislikes int    `json:"dislikes"`
}

type MineItem struct {
	EntryID string `json:"entryId"`
	Vote    string `json:"vote"`
}

func VoterKey(owner authz.Owner, salt string) string {
	raw := string(owner.Kind) + ":" + owner.ID + ":" + salt
	sum := sha256.Sum256([]byte(raw))
	return hex.EncodeToString(sum[:])
}

func ValidVote(v string) bool {
	return v == VoteLike || v == VoteDislike || v == ""
}

func (s Service) Tally(entryID string) (Tally, error) {
	m, err := s.Tallies([]string{entryID})
	if err != nil {
		return Tally{}, err
	}
	return m[entryID], nil
}

func (s Service) Tallies(entryIDs []string) (map[string]Tally, error) {
	out := make(map[string]Tally, len(entryIDs))
	if len(entryIDs) == 0 {
		return out, nil
	}
	placeholders := make([]string, 0, len(entryIDs))
	params := dbx.Params{}
	for i, id := range entryIDs {
		key := fmt.Sprintf("i%d", i)
		placeholders = append(placeholders, "{:"+key+"}")
		params[key] = id
	}
	q := "SELECT entryId, vote, COUNT(*) AS n FROM useful_votes " +
		"WHERE entryId IN (" + strings.Join(placeholders, ",") + ") " +
		"GROUP BY entryId, vote"
	var rows []dbx.NullStringMap
	if err := s.App.DB().NewQuery(q).Bind(params).All(&rows); err != nil {
		return nil, err
	}
	for _, row := range rows {
		id := row["entryId"].String
		vote := row["vote"].String
		n, _ := strconv.ParseInt(row["n"].String, 10, 64)
		t := out[id]
		switch vote {
		case VoteLike:
			t.Likes += int(n)
		case VoteDislike:
			t.Dislikes += int(n)
		}
		out[id] = t
	}
	for _, id := range entryIDs {
		if _, ok := out[id]; !ok {
			out[id] = Tally{}
		}
	}
	return out, nil
}

func (s Service) Get(owner authz.Owner, entryID string) (VoteResult, error) {
	vk := VoterKey(owner, s.Salt)
	rec, err := s.App.FindFirstRecordByFilter(
		"useful_votes",
		"entryId = {:e} && voterKey = {:v}",
		dbx.Params{"e": entryID, "v": vk},
	)
	vote := ""
	if err == nil {
		vote = rec.GetString("vote")
	} else if !errors.Is(err, sql.ErrNoRows) {
		return VoteResult{}, err
	}
	t, err := s.Tally(entryID)
	if err != nil {
		return VoteResult{}, err
	}
	return VoteResult{EntryID: entryID, Vote: vote, Likes: t.Likes, Dislikes: t.Dislikes}, nil
}

func (s Service) Toggle(owner authz.Owner, entryID, vote string) (VoteResult, error) {
	entryID = strings.TrimSpace(entryID)
	if entryID == "" {
		return VoteResult{}, fmt.Errorf("entryId required")
	}
	if !ValidVote(vote) {
		return VoteResult{}, fmt.Errorf("vote must be like, dislike or empty")
	}
	vk := VoterKey(owner, s.Salt)
	col, err := s.App.FindCollectionByNameOrId("useful_votes")
	if err != nil {
		return VoteResult{}, err
	}
	err = s.App.RunInTransaction(func(txApp core.App) error {
		return upsertVote(txApp, col, owner, entryID, vk, vote)
	})
	if err != nil {

		if !isUniqueConflict(err) {
			return VoteResult{}, err
		}
		err = s.App.RunInTransaction(func(txApp core.App) error {
			return upsertVote(txApp, col, owner, entryID, vk, vote)
		})
		if err != nil {
			return VoteResult{}, err
		}
	}
	return s.Get(owner, entryID)
}

func upsertVote(txApp core.App, col *core.Collection, owner authz.Owner, entryID, vk, vote string) error {
	rec, err := txApp.FindFirstRecordByFilter(
		"useful_votes",
		"entryId = {:e} && voterKey = {:v}",
		dbx.Params{"e": entryID, "v": vk},
	)
	notFound := errors.Is(err, sql.ErrNoRows)
	if err != nil && !notFound {
		return err
	}
	if vote == "" {
		if notFound {
			return nil
		}
		return txApp.Delete(rec)
	}
	if notFound {
		rec = core.NewRecord(col)
		rec.Set("entryId", entryID)
		rec.Set("voterKey", vk)
		rec.Set("ownerKind", string(owner.Kind))
		rec.Set("ownerId", owner.ID)
	} else if rec.GetString("vote") == vote {
		return nil
	}
	rec.Set("vote", vote)
	return txApp.Save(rec)
}

func isUniqueConflict(err error) bool {
	if err == nil {
		return false
	}
	msg := strings.ToLower(err.Error())
	return strings.Contains(msg, "unique constraint")
}

func (s Service) ListMine(owner authz.Owner) ([]MineItem, error) {
	vk := VoterKey(owner, s.Salt)
	records, err := s.App.FindRecordsByFilter(
		"useful_votes",
		"voterKey = {:v}",
		"entryId",
		0, 0,
		dbx.Params{"v": vk},
	)
	if err != nil {
		return nil, err
	}
	out := make([]MineItem, 0, len(records))
	for _, rec := range records {
		id := strings.TrimSpace(rec.GetString("entryId"))
		vote := rec.GetString("vote")
		if id == "" || !ValidVote(vote) || vote == "" {
			continue
		}
		out = append(out, MineItem{EntryID: id, Vote: vote})
	}
	return out, nil
}
