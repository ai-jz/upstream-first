## Now fix your edit

You have already made the edit, and the second agent found something that blocks it. Read in `tmp/refresh-pages/`:

- `review.json`: its findings;
- `page.diff`: your edit so far;
- `update.json`: what you returned for it.

Check each finding marked `blocking` against the rule files. Fix what they confirm, by the same rules as before, and leave the rest of your edit as it is. The pull request shows the other findings, so do not edit for them. The second agent then reviews the whole edit again.

Return `changes` and `elsewhere` for the whole edit as it is now, not only for what you fixed: they replace `update.json`.
