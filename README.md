# Beitar Jerusalem calendar

Auto-updating iCalendar feed of Beitar Jerusalem fixtures, built from the
[FotMob](https://www.fotmob.com/teams/8173/overview/beitar-jerusalem) team page (team id 8173).

- Games with no confirmed date or kick-off time are hidden until FotMob sets one.
- Every game has an alert 2 days before kick-off.
- A GitHub Actions workflow regenerates `beitar-jerusalem.ics` every 6 hours.
  (Scheduled workflows only run from the default branch, `main`.)

## Subscribe (iPhone)

Settings → Calendar → Accounts → Add Account → Other → Add Subscribed Calendar, then enter:

    https://raw.githubusercontent.com/custompanda/Beitar-jerusalem-calendar-/main/beitar-jerusalem.ics

Or open `webcal://raw.githubusercontent.com/custompanda/Beitar-jerusalem-calendar-/main/beitar-jerusalem.ics`
on the phone. iOS decides how often to re-fetch a subscribed calendar (typically hours), so
changes can take a while to show up.

## Run locally

    python3 generate_calendar.py            # writes beitar-jerusalem.ics

Standard library only, Python 3.8+.
