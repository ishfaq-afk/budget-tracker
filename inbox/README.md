# Receipt inbox

Upload receipt photos here (Add file → Upload files → Commit changes).

When the owner tells Claude "check inbox":
1. Claude reads every photo in this folder and reports what it found.
2. Each photo it has read is moved to `inbox/read/` (marked as read).
3. The tracker is updated **only after the owner approves**.
4. After a receipt is added to the tracker, its original photo is deleted from `inbox/read/` (a blurred copy is kept in `receipts/`).
