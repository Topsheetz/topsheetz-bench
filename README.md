# TopSheetz Bench
Offline ski and snowboard tuning lookups and service log for the TopSheetz shop. Open on a phone in Chrome and choose "Install app".

No customer data is stored in this repository. Records live on the shop's devices and, when sync is on, in one file in the shop's own Google Drive.
`apps-script/Code.gs` is the optional script that copies Shopify bookings into that file. Its Shopify secret is kept only in the script's own settings.

## Service records
New services are signed with a technician PIN and locked; changes become amendments. The spreadsheet and print layout both come from `tools/build_form.py`: edit it and run `python3 tools/build_form.py` to rebuild the form block in `index.html`. PINs are stored only as salted hashes, in the synced data, never in this repository or in transfer files.
