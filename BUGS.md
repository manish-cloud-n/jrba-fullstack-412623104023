# Bug Fix Report - Aadukalam Sports Arena

## Task 4 - Debugging, Testing and Version Control

| #   | Ticket                       | Side                       | Cause in the code                                              | Fix                                                   | Test that proves it                     |
| --- | ---------------------------- | -------------------------- | -------------------------------------------------------------- | ----------------------------------------------------- | --------------------------------------- |
| 1   | T1 - Quote validation failed | Client (contract mismatch) | buildQuoteUrl() sends start instead of start_hour              | Changed start to start_hour                           | T1 quote URL uses correct parameter     |
| 2   | T2 - Total displays NaN      | Client                     | quoteSummary() reads quote.total_amount instead of quote.total | Changed total_amount to total                         | T2 quote summary displays correct total |
| 3   | T3 - Incorrect 6 PM pricing  | Server                     | is_peak() uses > instead of >=                                 | Changed the comparison to >= PEAK_FROM                | test_peak_hour                          |
| 4   | T4 - Cannot book 9 PM slot   | Server                     | check_slot() rejects bookings ending exactly at 22:00          | Changed >= CLOSE_HOUR to > CLOSE_HOUR                 | test_closing_hour                       |
| 5   | T5 - Incorrect GST rounding  | Server                     | int() truncates the GST decimal value                          | Used (subtotal \* GST_PERCENT + 50) // 100            | test_gst_rounding                       |
| 6   | T6 - Incorrect Indian date   | Client                     | todayISO() returns the UTC date instead of IST                 | Added the IST offset of 330 minutes before formatting | T6 todayISO returns Indian date         |

## AI Assistance

ChatGPT assisted in identifying the root causes, explaining
the corrections and preparing regression tests.

## Test Commands

Python:
python -m pytest -v

JavaScript:
node --test tests/quote.test.js
