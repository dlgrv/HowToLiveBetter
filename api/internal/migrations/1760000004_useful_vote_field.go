package migrations

import (
	"github.com/pocketbase/pocketbase/core"
)

func init() {
	core.AppMigrations.Register(upUsefulVoteField, downUsefulVoteField, "1760000004_useful_vote_field.go")
}

func upUsefulVoteField(app core.App) error {
	col, err := app.FindCollectionByNameOrId("useful_votes")
	if err != nil {
		return err
	}
	col.Fields.Add(&core.TextField{Name: "vote", Max: 8})
	if err := app.Save(col); err != nil {
		return err
	}

	if _, err := app.DB().NewQuery("UPDATE useful_votes SET vote = 'like' WHERE useful = true").Execute(); err != nil {
		return err
	}
	col, err = app.FindCollectionByNameOrId("useful_votes")
	if err != nil {
		return err
	}
	col.Fields.RemoveByName("useful")
	return app.Save(col)
}

func downUsefulVoteField(app core.App) error {
	col, err := app.FindCollectionByNameOrId("useful_votes")
	if err != nil {
		return err
	}
	col.Fields.Add(&core.BoolField{Name: "useful"})
	if err := app.Save(col); err != nil {
		return err
	}
	if _, err := app.DB().NewQuery("UPDATE useful_votes SET useful = (vote = 'like')").Execute(); err != nil {
		return err
	}
	col, err = app.FindCollectionByNameOrId("useful_votes")
	if err != nil {
		return err
	}
	col.Fields.RemoveByName("vote")
	return app.Save(col)
}
