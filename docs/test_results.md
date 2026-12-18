# Test Results

**Command:** `python -m unittest tests.test_scenarios -v -b`  
**Date:** 18.12.2026  
**Result:** 28 tests, 28 passed, 0 failed

## Automatic Scenarios

| # | Scenario | Checks | Patterns | Result |
|---|---|---|---|---|
| 1 | Accounts | Registration, duplicate email, short password, login, wrong password, admin account, empty dashboard | Singleton | PASS |
| 2 | Search and filters | Sample fare (Almaty–Beijing), no direct flights to Tokyo, airport filter, domestic filter, sorting by price | Singleton | PASS |
| 3 | Price calculation | Domestic child discount (40%), international child discount (20%), age boundaries (12 and 18 years), service prices, discount from total, Business class services | Factory, Decorator, Strategy | PASS |
| 4 | Booking life cycle | Family booking, Created → Paid → Cancelled, seat reservation and release, duplicate payment prevention, prevention of double booking of the same seat, incomplete Builder validation | Builder, State | PASS |
| 5 | Flight status and notifications | Delay notifications for passengers of the affected flight, short delay rejection, flight status restoration, cancellation of bookings and refunds, final flight statuses | State, Observer | PASS |
| 6 | Access control | Hiding another user's ticket, preventing unauthorized payment or cancellation, marking notifications as read only by their owner | Facade | PASS |
| 7 | Pattern unit tests | Singleton identity, Factory ticket classes, forbidden State transitions, Observer attach/detach | All patterns | PASS |

## Manual Scenarios (Browser Testing)

| # | Scenario | Expected Result | Result |
|---|---|---|---|
| M1 | Sign up, log in, and log out | Dashboard displays the user profile; logging out returns to the login page | PASS |
| M2 | Book 2 adults and 1 child on the Almaty–Seoul route | Three passenger tickets are generated; the child receives the applicable discount; the total is calculated correctly | PASS |
| M3 | Pay for and then cancel a booking | Booking status changes; refund information and a notification are displayed | PASS |
| M4 | Admin delays a flight | Passengers of the affected flight receive a notification with the updated departure time | PASS |
| M5 | Open another user's e-ticket (`/ticket/<id>`) | Access is denied; the user is redirected to My Tickets with an error message | PASS |

## Automated Test Execution Output

```text
Ran 28 tests in 4.119s

OK
```

**Summary:** All 28 automated tests passed successfully. No test failures were reported.