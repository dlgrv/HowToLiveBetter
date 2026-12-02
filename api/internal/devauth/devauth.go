package devauth

import (
	"database/sql"
	"errors"
	"net/http"

	"github.com/dlgrv/HowToLiveBetter/api/internal/config"
	"github.com/pocketbase/pocketbase/core"
	"github.com/pocketbase/pocketbase/tools/router"
	"github.com/pocketbase/pocketbase/tools/security"
)

const DevEmail = "dev@localhost.dev"

func Register(g *router.RouterGroup[*core.RequestEvent], cfg config.Config) {
	if !cfg.Dev {
		return
	}
	g.GET("/dev/status", func(e *core.RequestEvent) error {
		return e.JSON(http.StatusOK, map[string]any{"enabled": true})
	})
	g.POST("/dev/login", func(e *core.RequestEvent) error {
		user, err := findOrCreateDevUser(e.App)
		if err != nil {
			return e.InternalServerError("dev user failed", err)
		}
		token, err := user.NewAuthToken()
		if err != nil {
			return e.InternalServerError("dev token failed", err)
		}
		return e.JSON(http.StatusOK, map[string]any{
			"token": token,
			"email": DevEmail,
		})
	})
}

func findOrCreateDevUser(app core.App) (*core.Record, error) {
	col, err := app.FindCollectionByNameOrId("users")
	if err != nil {
		return nil, err
	}
	user, findErr := app.FindAuthRecordByEmail(col, DevEmail)
	if findErr == nil {
		return user, nil
	}
	if !errors.Is(findErr, sql.ErrNoRows) {
		return nil, findErr
	}
	user = core.NewRecord(col)
	user.Set("email", DevEmail)
	user.Set("password", security.RandomString(24))
	user.Set("verified", true)
	user.Set("name", "Dev")
	if err := app.Save(user); err != nil {
		return nil, err
	}
	return user, nil
}
