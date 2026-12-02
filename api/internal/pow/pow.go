package pow

import (
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"strconv"
	"time"
)

const (
	ChallengeTTL = 10 * time.Minute
	NonceMaxLen  = 64
)

var (
	ErrUnknown  = errors.New("pow challenge unknown")
	ErrInvalid  = errors.New("pow solution invalid")
	ErrTooLarge = errors.New("pow nonce too large")
)

func challengeId() string {
	var b [16]byte
	if _, err := rand.Read(b[:]); err != nil {
		panic(err)
	}
	return hex.EncodeToString(b[:])
}

func Issue() string {
	return challengeId()
}

func stamp(id, nonce string) string {
	return id + "." + nonce
}

func meets(sum [32]byte, bits int) bool {
	full := bits / 8
	rem := uint(bits % 8)
	for i := 0; i < full; i++ {
		if sum[i] != 0 {
			return false
		}
	}
	if rem != 0 && sum[full]>>(8-rem) != 0 {
		return false
	}
	return true
}

func validIdFormat(id string) bool {
	if len(id) != 32 {
		return false
	}
	_, err := hex.DecodeString(id)
	return err == nil
}

func Verify(id, nonce string, bits int) error {
	if len(nonce) == 0 || len(nonce) > NonceMaxLen {
		return ErrInvalid
	}
	if !validIdFormat(id) {
		return ErrUnknown
	}
	sum := sha256.Sum256([]byte(stamp(id, nonce)))
	if !meets(sum, bits) {
		return ErrInvalid
	}
	return nil
}

func EncodeNonce(n uint64) string {
	return strconv.FormatUint(n, 10)
}

func Solve(id string, bits int) string {
	for n := uint64(0); ; n++ {
		nonce := EncodeNonce(n)
		sum := sha256.Sum256([]byte(stamp(id, nonce)))
		if meets(sum, bits) {
			return nonce
		}
	}
}
