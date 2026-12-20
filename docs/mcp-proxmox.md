## Usage

Reference for [mcp-proxmox](../mcp-proxmox/README.md): every tool, setting and limit. Every path a tool takes is
relative to the share root and jailed there; symlinks and `..` that leave the share are rejected.

## Tools

```
Proxmox
├── Browse
│   ├── list_directory
│   ├── directory_tree
│   ├── search_files
│   ├── search_content
│   ├── get_file_info
│   └── disk_usage
├── Read
│   ├── read_file
│   ├── view_image
│   └── read_file_base64
├── Write
│   ├── write_file
│   ├── create_directory
│   ├── move_path
│   ├── copy_path
│   └── delete_path
├── Extract
│   ├── list_sheets
│   ├── read_sheet
│   ├── extract_sheet_images
│   ├── extract_pdf_text
│   ├── view_pdf_page
│   ├── extract_docx_text
│   ├── extract_pptx_text
│   └── extract_document_images
├── Build
│   ├── build_xlsx
│   ├── build_docx
│   ├── build_pptx
│   └── build_pdf
├── Edit
│   ├── edit_docx
│   ├── edit_pptx
│   ├── write_cells
│   ├── add_chart
│   ├── pdf_pages
│   └── merge_pdfs
├── Convert
│   ├── convert_to_pdf
│   ├── ocr_text
│   ├── list_archive
│   └── extract_archive
├── Transfer
│   ├── download_link
│   ├── upload_link
│   └── fetch_url
└── Transfer archives
    ├── unzip_transfer
    ├── zip_transfer
    └── zip_password
```

1. **Browse:** `search_files` matches names, `search_content` text inside files.
2. **Read:** `read_file` is paged (`start_line`, `max_lines`); `view_image` takes png, jpg, gif and webp up to 8 MB;
   `read_file_base64` is for small binaries only.
3. **Extract:** office files are unpacked on the server and returned as text, capped at 100k characters; the tool
   says when it truncates.
4. **`list_sheets`:** sheet names, range and image count per sheet. Reads only the package XML, so a 100 MB
   workbook takes seconds.
5. **`read_sheet`:** one sheet as markdown or CSV, paged like `read_file`; the first column is the Excel row
   number. `formulas=true` shows formulas instead of values.
6. **`extract_sheet_images`:** writes each embedded picture to `<folder>/_images/<workbook>/<sheet>_<cell>.png`
   and returns a list (sheet, cell, file); pictures not anchored to a sheet go to `_unplaced/`. `inline=true`
   returns up to 20 images in the reply instead, needed on a read-only share.
7. **`extract_pdf_text`:** page text, `pages="1-5,12"`. Pages without text are reported as scanned (use
   `ocr_text`).
8. **`view_pdf_page`:** one page as a picture, for scans, signatures, stamps and layouts.
9. **`extract_document_images`:** pictures out of a docx (in order) or pptx (by slide).
10. **Build:** Claude writes markdown or CSV, the server makes the real file and replies with a download link.
    Existing files are kept unless `overwrite=true`.
11. **`build_xlsx`:** CSV or markdown tables, one or many sheets. Numbers become numbers; the header is bold,
    frozen and filterable. `charts` adds native Excel charts (column, bar, line, pie, scatter, area, doughnut).
12. **`build_pptx`:** each `# Heading` or `---` starts a slide; `Notes:` lines become speaker notes.
13. **`build_pdf`:** A4.
14. **Markdown:** `#` headings, paragraphs, `-` and `1.` lists (two levels), tables, fenced code, `**bold**`,
    `*italic*`, `` `code` ``, and a `---` line for a page break.
15. **Edit:** changes the file in place and replies with a download link. Writes are atomic (temp file, then
    rename).
16. **`edit_docx`, `edit_pptx`:** find and replace in body, tables, headers, footers, grouped shapes and speaker
    notes. Fonts and styles survive, and a match split across formatting is still found.
17. **`write_cells`:** changes cells (`"=..."` is a formula) or appends rows; pictures, charts, comments and
    validation are kept. A workbook with shapes, text boxes, slicers, form controls or in-cell pictures is refused
    unless `force=true`, as saving would drop them.
18. **`add_chart`:** a native chart into an existing workbook, same spec as `build_xlsx`.
19. **`pdf_pages`, `merge_pdfs`:** extract, remove or rotate pages into a new PDF; join PDFs.
20. **`convert_to_pdf`:** docx, xlsx, pptx, odt, ods, odp, rtf, csv, txt and html through LibreOffice.
21. **`ocr_text`:** scanned PDFs (20 pages per call) and images. Other languages need `tesseract-ocr-<lang>` in the
    image.
22. **`list_archive`, `extract_archive`:** zip and tar. Listing reads only the index, fine on multi-GB files.
    Extraction takes names or globs; members that try to leave the destination are skipped.
23. **Transfer:** tool results pass through Claude's context, so files move by link instead.
24. **`download_link`:** a link that downloads the file in any browser; a folder arrives as a zip.
25. **`upload_link`:** a link to a drop-zone page (phone or PC); files land in that folder, an existing name gets a
    numbered copy. `curl -T file "<url>/"` works too.
26. **`fetch_url`:** the server downloads a public URL into the share (Drive `uc?export=download&id=`, Dropbox
    `?dl=1`, GitHub releases). Private and LAN addresses are refused.
27. **Transfer archives:** the owner's password-protected 7z, with no extension (`20261102-143015`) and split into
    `.001`, `.002` ... parts over 500 MB.
28. **`unzip_transfer`:** 7z or zip, any part of a split set (missing parts are named). Default destination
    `<name>-extracted` beside it. A `password` given here is used once, never saved; with no working password it
    answers `need_password`.
29. **`zip_transfer`:** encrypted 7z with file names hidden, split over `split_mb` (default 500, 0 never), with
    download links.
30. **`zip_password`:** `set`, `forget` or `status`. The password is never returned.
31. **Read-only:** `MCP_READ_ONLY=1` removes Write, Build, Edit, Transfer archives, `upload_link`, `fetch_url`,
    `convert_to_pdf` and `extract_archive`.

## Links

```
https://<hostname>
└── /files/<signed link>
```

1. **Signing:** each link is signed with a key derived from the token, so the token never appears in a link and
   changing it voids every link.
2. **Lifetime:** 60 minutes by default (`MCP_LINK_MINUTES`), at most 7 days.
3. **`MCP_PUBLIC_URL`:** the address in links. Without it links work only on the LAN.
4. **`lan_url`:** every link also comes with a LAN address, which skips Cloudflare at home or over a Tailscale
   subnet router. In Docker set `MCP_PRIVATE_URL` to `http://<host-ip>:5001` or a MagicDNS name, as the
   container cannot see the host's address.
5. **Size:** Cloudflare's free plan caps uploads at 100 MB per file; use `lan_url` for larger ones.

## Deploy

```
compose
├── ports
├── MCP_TOKEN
├── MCP_PUBLIC_URL
├── MCP_PRIVATE_URL
└── volumes
```

1. **`ports`:** `"<host port>:5001"`. To change the port, change only the left number, the port in
   `MCP_PRIVATE_URL` and the Cloudflare Tunnel target, then redeploy. The connector URL stays the same.
2. **`MCP_TOKEN`:** `openssl rand -hex 32`. Changing it changes the connector URL and voids every link.
3. **`volumes`:** the folders Claude may see, mounted inside `/share` (`:ro` for read-only), plus `/data`.
4. **Update:** every push to `main` rebuilds the image; Watchtower picks it up. By hand: pull and redeploy.
5. **Claude Code:** `claude mcp add --transport http mcp-proxmox https://<hostname>/<TOKEN>/mcp`.

## Settings

```
environment
├── MCP_TOKEN
├── MCP_ROOT
├── MCP_READ_ONLY
├── MCP_NAME
├── MCP_TITLE
├── MCP_PUBLIC_URL
├── MCP_PRIVATE_URL
├── MCP_LINK_MINUTES
├── MCP_UPLOAD_MAX_BYTES
├── MCP_FETCH_MAX_BYTES
├── MCP_EXTRACT_MAX_BYTES
├── MCP_OCR_LANG
├── MCP_INHERIT
├── MCP_PORT
├── PUID
├── PGID
├── ZIPPER_CONFIG
└── ZIPPER_PASSWORD
```

1. **`MCP_TOKEN`:** required, at least 16 characters; use 32 random ones (`openssl rand -hex 32`).
2. **`MCP_ROOT`:** the folder shared, `/share` in the image; mount yours there.
3. **`MCP_READ_ONLY`:** `1` removes every tool that writes.
4. **`MCP_NAME`, `MCP_TITLE`:** the server name Claude sees (`mcp-proxmox`) and the display name (`Proxmox`).
5. **`MCP_PUBLIC_URL`, `MCP_PRIVATE_URL`, `MCP_LINK_MINUTES`:** see Links.
6. **Caps:** `MCP_UPLOAD_MAX_BYTES`, `MCP_FETCH_MAX_BYTES` and `MCP_EXTRACT_MAX_BYTES`, 4 GiB each by default.
7. **`MCP_OCR_LANG`:** the default OCR language, `eng`.
8. **`MCP_INHERIT`:** `1` (default) gives new files their folder's owner and permissions; `0` leaves them owned by
   root.
9. **`MCP_PORT`:** 5001.
10. **`PUID`, `PGID`:** the user the server runs as, `0` (root) by default; another user limits it to what that
    user may change.
11. **`ZIPPER_CONFIG`, `ZIPPER_PASSWORD`:** where the transfer-archive password is saved (`/data/zipper.json`), or
    a fixed password instead.

## Permissions

```
/share
├── <folder>
└── <folder>:ro
```

1. **Root:** the server runs as root, so it reads and changes every file in `/share`, whoever owns it.
2. **New files:** anything it creates (any tool, and uploads) gets the owner and group of the folder it lands in,
   that folder's permissions (files without x) and always read/write for owner and group, so the app or Samba
   users who own a folder can still change it.
3. **Replaced files:** keep their old owner and mode. Only root-owned items changed during the call are touched.
4. **`:ro`:** a read-only mount stays read-only.

## Image

```
ghcr.io/therepos/mcp-proxmox
├── 7-Zip
├── tesseract (English)
├── LibreOffice
└── openpyxl, pdfplumber, python-docx, python-pptx, reportlab
```

1. **Included:** everything above ships in the image.
2. **From source:** a missing program or library disables only the tool that needs it, which says what is missing;
   7z falls back to `py7zr`.
3. **`zipper.py`:** a copy of `therepos/skills` `zipper/scripts/zipper.py`; edit it there and copy it back.
