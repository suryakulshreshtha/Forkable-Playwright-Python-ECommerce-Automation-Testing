# Checklists

A checklist is the lightest useful test document: a reminder of *what* to look at, trusting the
tester to know *how*. Use one when writing full test cases would cost more than the risk justifies.

## 1. Five-minute smoke check

Run after every deployment to a test environment, before anyone spends time testing further. If any
line fails, stop and report: the build is not worth testing yet.

- [ ] The home page loads and shows featured products
- [ ] The catalogue lists products; search for `mug` finds one
- [ ] A product can be added to the cart; the badge updates
- [ ] The cart shows the right line total and an estimated total
- [ ] Checkout accepts an address and the test card `4242 4242 4242 4242`
- [ ] An order is confirmed with a number and a total
- [ ] The demo shopper can sign in and sees the account page

Automated equivalent:

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `pytest -m smoke` | `pytest -m smoke` |

## 2. E-commerce risk checklist

Questions worth asking of **any** online shop. Use it when planning tests for a new feature.

**Money**

- [ ] Is every amount recalculated on the server, or does the server trust a total sent by the page?
- [ ] Do the cart, the checkout, the confirmation, the invoice and the email all show the same total?
- [ ] What happens exactly on, one cent below and one cent above each threshold?
- [ ] How are fractions of a cent rounded, and is it the same everywhere?
- [ ] Can two discounts be combined? Should they be?
- [ ] Is tax calculated before or after discounts, and on delivery or not?
- [ ] Can a quantity, price or total be made negative or zero?

**Stock and orders**

- [ ] What happens when the last item sells while it sits in somebody's cart?
- [ ] Can two shoppers buy the same last item at the same moment?
- [ ] Does cancelling or returning put stock back?
- [ ] Which order states allow cancellation, and what about the others?
- [ ] What happens if **Place order** is clicked twice, or the page is reloaded just after?

**Payment**

- [ ] Declined card, expired card, insufficient funds: is each message clear, and can the shopper retry?
- [ ] Can an order be placed without a successful payment?
- [ ] Can a payment authorisation be reused for a second order, or by another shopper?
- [ ] If payment succeeds but the order then fails, what happens to the money?
- [ ] Is card data kept out of the shop's own pages, logs and API responses?

**Accounts and privacy**

- [ ] Can one shopper see another's orders, addresses or invoices by changing an id in the address bar?
- [ ] Do sign-in and password-reset messages reveal whether an email is registered?
- [ ] Is the cart kept when a guest signs in?
- [ ] After signing out, does the Back button show private pages?

**Finding products**

- [ ] Is search forgiving of case, spaces and plurals?
- [ ] Do filters, sort and pagination work together, and survive a reload and a shared link?
- [ ] Is every product reachable, and shown exactly once, when paging through results?
- [ ] What does "no results" look like?

**Everyone, everywhere**

- [ ] Can the whole purchase be completed with a keyboard? With a screen reader? At 200% zoom?
- [ ] Does it work at phone width, and with touch?
- [ ] Are dates, currencies and number formats right for the shopper's locale?
- [ ] What happens on a slow connection, or when a third-party service is down?

## 3. Is this check worth automating?

Score each statement 0 (no), 1 (partly) or 2 (yes).

| Statement | Score |
|---|:--:|
| It will be run again on every release (or more often) | |
| It has one definite expected result that a program can compare | |
| The feature is stable: the test will not need rewriting within a month | |
| Doing it by hand is slow, boring or easy to get wrong | |
| A failure would matter (money, data, a main journey) | |
| It can be checked below the UI (unit or API), where automation is cheap | |

**9 to 12:** automate now. **5 to 8:** automate the cheapest layer of it, keep the rest manual.
**0 to 4:** keep it manual, or do it as exploratory testing.

## 4. Release sign-off

- [ ] Every requirement in scope is covered by an automated test or an executed manual test case
- [ ] The automated suite passes on Chromium, Firefox and WebKit
- [ ] No open Critical or High defects; Medium and Low have been triaged with the product owner
- [ ] Exploratory charters for the release have been run and the notes reviewed
- [ ] The accessibility scans pass, and a manual keyboard and screen-reader pass has been done
- [ ] Known issues are written down and shared with support
- [ ] Test hooks are disabled in the production configuration
