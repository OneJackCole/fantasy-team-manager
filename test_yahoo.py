"""One-time Yahoo sign-in, then a check that your teams are visible.

Before the first run, create oauth2.json (git-ignored) with your Yahoo app's credentials:
    {"consumer_key": "...", "consumer_secret": "..."}
The app's Redirect URI on the Yahoo Developer page must be https://localhost:8080 (see
yahoo_api.REDIRECT_URI). Running this opens Yahoo's sign-in; afterwards the browser lands on a
localhost page that doesn't load - copy the `code=` value from its address bar and paste it in.
The tokens are saved into the same file. Once it connects,
it marks the file "enabled", which switches live Yahoo rosters on for local runs.
"""
import json

from yahoo_oauth import OAuth2

import fantasy
import yahoo_api


def forget_tokens():
    """Keep only the app's key and secret in oauth2.json, so the next OAuth2() signs in."""
    data = json.loads(yahoo_api.OAUTH_FILE.read_text(encoding='utf-8'))
    keep = {k: data[k] for k in ('consumer_key', 'consumer_secret') if k in data}
    yahoo_api.OAUTH_FILE.write_text(json.dumps(keep, indent=4), encoding='utf-8')


def test_connection():
    print("After you sign in, the browser goes to a localhost page that won't load. That's "
          "expected:\ncopy the value after 'code=' in its address bar and paste it below.\n")
    try:
        sc = OAuth2(None, None, from_file='oauth2.json', callback_uri=yahoo_api.REDIRECT_URI)
        if not sc.token_is_valid():
            sc.refresh_access_token()
    except KeyError:
        # Yahoo refused the saved refresh token (revoked, or issued before the app's
        # permissions changed): forget the tokens and sign in again
        print("The saved Yahoo token no longer works - signing in again.\n")
        forget_tokens()
        sc = OAuth2(None, None, from_file='oauth2.json', callback_uri=yahoo_api.REDIRECT_URI)

    yahoo_api.enable()
    teams = yahoo_api.my_teams()
    yahoo_api.mark_enabled()
    print("Connected - live Yahoo rosters are now on for local runs. Your Yahoo NHL teams:")
    for t in teams:
        print(f"  {t['name']}")

    # Each league file's team_name must match a Yahoo team for live rosters
    names = {t['name'].strip().lower() for t in teams}
    for league in fantasy.available_leagues():
        with open(fantasy.LEAGUES_DIR / f"{league}.json", encoding='utf-8') as f:
            team_name = json.load(f).get('team_name', '')
        status = 'matched' if team_name.strip().lower() in names else 'NOT FOUND - fix team_name'
        print(f"leagues/{league}.json team_name {team_name!r}: {status}")


if __name__ == '__main__':
    test_connection()
