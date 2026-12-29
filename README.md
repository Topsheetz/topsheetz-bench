# TopSheetz Bench
Offline ski and snowboard tuning lookups and service log for the TopSheetz shop. Open on a phone in Chrome and choose "Install app".

No customer data is stored in this repository. Records live on the shop's devices and, when sync is on, in one file in the shop's own Google Drive.
`apps-script/Code.gs` is the optional script that copies Shopify bookings into that file. Its Shopify secret is kept only in the script's own settings.

## Service records
New services are signed with a technician PIN and locked; changes become amendments. The spreadsheet and print layout both come from `tools/build_form.py`: edit it and run `python3 tools/build_form.py` to rebuild the form block in `index.html`. PINs are stored only as salted hashes, in the synced data, never in this repository or in transfer files.

## Forms
The Forms tab prints the drop-off agreements and receives customer forms. Received forms live under `forms` in the sync file; `normForm` in `index.html` defines the accepted shape and rebuilds every form from known fields. The website does not send forms yet.

## Deleting records
Customers and services are deleted with a reason and a technician's PIN. Binding work asks for an export first. Each deletion is kept in the deletion log in Admin (`dlog` in the sync file) for at least 5 years after the last service.
Exports go to `TopSheetz Bench exports/<customer>/`, with digital pre-service agreements as PDFs in a `Service agreements` subfolder. `AGREE` in `index.html` holds the wording of each agreement version: add new versions there and never edit one customers have signed.

## Admin
Tap the logo. Technicians, the test device, the deletion log and clearing this device live there; new record-keeping tools that are not part of a tune belong there too.
