# User Acceptance Tests (UAT)

UAT checks the app from a real user's point of view. The **Automated cover** column shows which automated test proves the same behaviour through the API. The **Browser result** column is for you: open `http://127.0.0.1:5000`, follow the steps, and tick Pass or Fail (I could not run a browser for you).

| ID | User story | Steps | Expected result | Automated cover | Browser result |
|----|-----------|-------|-----------------|-----------------|----------------|
| UAT-01 | I can record an expense | Fill title "Lunch", amount 12.50, category Food, today's date, click **Add expense** | Row appears in table; Total shows 12.50; Entries shows 1 | `test_full_user_journey` | ☐ Pass ☐ Fail |
| UAT-02 | I get help when I enter bad data | Leave title empty (or enter amount -5) and submit | A red message explains the problem; nothing is added | `test_validation_errors`, `test_tiny_amount_that_rounds_to_zero` | ☐ Pass ☐ Fail |
| UAT-03 | I can see where my money goes | Add Food 20 and Transport 5 | Category bars show Food larger than Transport; Total 25.00 | `test_summary`, `test_full_user_journey` | ☐ Pass ☐ Fail |
| UAT-04 | I can filter by category | Choose **Food** in the filter | Only Food rows are listed; choose "All categories" to restore | `test_filter_by_category_and_date` | ☐ Pass ☐ Fail |
| UAT-05 | I can delete a mistake | Click **Delete** on a row | Row disappears; Total and Entries update | `test_delete`, `test_delete_twice` | ☐ Pass ☐ Fail |
| UAT-06 | My data is still there tomorrow | Add an expense, stop the server, run `python run.py` again, reload | The expense is still listed | `test_data_persists_across_restart` | ☐ Pass ☐ Fail |
| UAT-07 | I can use any language | Add title "खाना 🍛" | Title displays correctly in the table | `test_unicode_and_emoji_title` | ☐ Pass ☐ Fail |
| UAT-08 | Malicious text is harmless | Add title `<script>alert(1)</script>` | Text shows literally; no pop-up appears | `test_html_and_sql_in_title_stored_literally` | ☐ Pass ☐ Fail |

**Tester name:** ____________  **Date:** ____________  **Browser:** ____________
