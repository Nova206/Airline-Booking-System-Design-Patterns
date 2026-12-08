# Test results

Command: `python -m unittest tests.test_scenarios -v -b`
Date: ____        Result: ____ tests, ____ passed, ____ failed

## Automatic scenarios

| # | Scenario | Checks | Patterns | Result |
|---|---|---|---|---|
| 1 | Accounts | register, duplicate email, short password, login, wrong password, admin account, empty dashboard | Singleton | |
| 2 | Search and filters | real price 138 023 ₸ (Almaty-Beijing, 9 Dec), no direct flights to Tokyo, airport filter, domestic filter, sort by price | Singleton | |
| 3 | Price calculation | domestic child 40%, international child 20%, age borders (12 and 18 years), services price, discount from total, Business includes services | Factory, Decorator, Strategy | |
| 4 | Booking life cycle | family booking, Created -> Paid -> Cancelled, seats reserved and freed, double payment forbidden, same seat twice forbidden, incomplete Builder | Builder, State | |
| 5 | Flight status and notifications | delay notifies only passengers, short delay rejected, restore, cancelled flight cancels bookings and refunds paid ones, final statuses | State, Observer | |
| 6 | Access control | foreign ticket hidden, foreign booking cannot be paid or cancelled, "mark as read" only for the owner | Facade | |
| 7 | Pattern unit tests | Singleton identity, Factory classes, forbidden transitions, Observer attach/detach | all | |

## Manual scenarios (in the browser)

| # | Scenario | Expected | Result |
|---|---|---|---|
| M1 | Sign up, log in, log out | dashboard with profile, log out returns to login | |
| M2 | Book 2 adults + 1 child, Almaty-Seoul | three receipts, child has -20%, total is the sum | |
| M3 | Pay, then cancel the booking | statuses change, refund message, notification appears | |
| M4 | Admin delays a flight | passenger gets a notification with the new time | |
| M5 | Open an e-ticket of another user (`/ticket/<id>`) | redirect to My tickets with an error | |

Paste the terminal output of the test command below:

(output)