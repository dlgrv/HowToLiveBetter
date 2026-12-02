package merge

import (
	"fmt"

	"github.com/pocketbase/dbx"

	"github.com/dlgrv/HowToLiveBetter/api/internal/authz"
	"github.com/dlgrv/HowToLiveBetter/api/internal/library"
	"github.com/dlgrv/HowToLiveBetter/api/internal/selfcheck"
	"github.com/dlgrv/HowToLiveBetter/api/internal/useful"
	"github.com/pocketbase/pocketbase/core"
)

type Service struct {
	App      core.App
	Library  library.Service
	VoteSalt string
}

type Result struct {
	BookmarksMerged int  `json:"bookmarksMerged"`
	ReadingMerged   bool `json:"readingMerged"`
	SelfcheckMerged int  `json:"selfcheckMerged"`
}

func (s Service) MergeGuestIntoUser(guestID, userID string) (Result, error) {
	var res Result
	err := s.App.RunInTransaction(func(txApp core.App) error {
		guest, err := txApp.FindRecordById("guest_sessions", guestID)
		if err != nil {
			return fmt.Errorf("guest not found")
		}
		if guest.GetString("status") != "active" {
			return fmt.Errorf("guest already merged or revoked")
		}
		lib := library.Service{App: txApp}
		gOwner := authz.Owner{Kind: authz.KindGuest, ID: guestID}
		uOwner := authz.Owner{Kind: authz.KindUser, ID: userID}

		bms, reading, err := lib.ExportForMerge(gOwner)
		if err != nil {
			return err
		}
		for _, bm := range bms {
			if err := lib.UpsertBookmark(uOwner, bm.EntryID, bm.Note); err != nil {
				return err
			}
			res.BookmarksMerged++
		}
		if reading.Chapter != "" {
			if err := lib.PutReading(uOwner, reading.Chapter, reading.Offset); err != nil {
				return err
			}
			res.ReadingMerged = true
		}

		sc := selfcheck.Service{App: txApp}
		gAns, err := sc.Get(gOwner)
		if err != nil {
			return err
		}
		if len(gAns) > 0 {
			uAns, err := sc.Get(uOwner)
			if err != nil {
				return err
			}
			if err := sc.Put(uOwner, selfcheck.Overlay(uAns, gAns)); err != nil {
				return err
			}
			res.SelfcheckMerged = len(gAns)
		}

		votes, err := txApp.FindRecordsByFilter("useful_votes",
			"ownerKind = 'guest' && ownerId = {:i}", "", 0, 0,
			dbx.Params{"i": guestID},
		)
		if err != nil {
			return err
		}
		newVK := useful.VoterKey(uOwner, s.VoteSalt)
		for _, v := range votes {
			entryID := v.GetString("entryId")
			gVote := v.GetString("vote")
			existing, findErr := txApp.FindFirstRecordByFilter(
				"useful_votes",
				"entryId = {:e} && voterKey = {:v}",
				dbx.Params{"e": entryID, "v": newVK},
			)
			if findErr == nil && existing != nil && existing.Id != v.Id {

				merged := gVote
				if merged == "" || (gVote != useful.VoteLike && existing.GetString("vote") == useful.VoteLike) {
					merged = existing.GetString("vote")
				}
				if merged == "" {
					if err := txApp.Delete(existing); err != nil {
						return err
					}
				} else {
					existing.Set("vote", merged)
					if err := txApp.Save(existing); err != nil {
						return err
					}
				}
				if err := txApp.Delete(v); err != nil {
					return err
				}
				continue
			}
			v.Set("ownerKind", "user")
			v.Set("ownerId", userID)
			v.Set("voterKey", newVK)
			if err := txApp.Save(v); err != nil {
				return err
			}
		}

		guest.Set("status", "merged")
		guest.Set("mergedToUserId", userID)
		return txApp.Save(guest)
	})
	return res, err
}
