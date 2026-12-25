## Usage

Reference for mcp-proxmox: every tool, setting and limit. Paths are relative to the share, and none can leave it.

## Structure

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
├── Transfer archives
│   ├── unzip_transfer
│   ├── zip_transfer
│   └── zip_password
└── Opengist
    ├── list_gists
    ├── read_gist
    ├── save_gist
    └── update_gist
```

- **Browse** - find files and folders.
  - **search_files** - matches names.
  - **search_content** - matches text inside files.
- **Read** - look at a file as it is.
  - **read_file** - text, a page at a time: `start_line`, `max_lines`.
  - **view_image** - png, jpg, gif and webp up to 8 MB.
  - **read_file_base64** - small binaries only.
- **Write** - write, create, move, copy and delete.
- **Extract** - text and pictures out of documents, up to 100k characters; the tool says when it cuts.
  - **list_sheets** - names, range and image count per sheet; quick even on a 100 MB workbook.
  - **read_sheet** - one sheet, a page at a time; the first column is the Excel row number. `formulas=true` shows formulas, not values.
  - **extract_sheet_images** - saves pictures to `<folder>/_images/<workbook>/<sheet>_<cell>.png`, or `_unplaced/` when not on a sheet.
    - **inline** - up to 20 images in the reply instead, needed on a read-only share: `inline=true`.
  - **extract_pdf_text** - text of all or some pages, and which pages are scans (use ocr_text): `pages="1-5,12"`.
  - **view_pdf_page** - one page as a picture, for scans, signatures and layouts.
  - **extract_document_images** - pictures out of a docx (in order) or pptx (by slide).
- **Build** - makes a real file from markdown or CSV, with a download link. Keeps an existing file unless `overwrite=true`.
  - **build_xlsx** - one or many sheets, header bold, frozen and filterable. Charts: column, bar, line, pie, scatter, area, doughnut.
  - **build_pptx** - each `# Heading` or `---` starts a slide; `Notes:` lines become speaker notes.
  - **build_pdf** - A4.
  - **Markdown** - headings, lists (two levels), tables, fenced code, bold, italic and code; `---` is a page break.
- **Edit** - changes the file in place, with a download link.
  - **edit_docx and edit_pptx** - find and replace everywhere, headers, footers and speaker notes included; formatting is kept.
  - **write_cells** - changes cells (`"=..."` is a formula) or appends rows; pictures, charts, comments and validation are kept.
    - **force** - a workbook with shapes, text boxes, slicers, form controls or in-cell pictures is refused; `force=true` saves it and loses them.
  - **add_chart** - a chart in an existing workbook, same options as build_xlsx.
  - **pdf_pages** - extracts, removes or rotates pages into a new PDF.
  - **merge_pdfs** - joins PDFs.
- **Convert** - changes the format, or opens an archive.
  - **convert_to_pdf** - docx, xlsx, pptx, odt, ods, odp, rtf, csv, txt and html.
  - **ocr_text** - images and scanned PDFs, 20 pages per call. Other languages need `tesseract-ocr-<lang>` in the image.
  - **list_archive** - contents of a zip or tar; fine on multi-GB files.
  - **extract_archive** - all of it, or names and globs; members that would leave the destination are skipped.
- **Transfer** - moves files by link, not through the chat.
  - **download_link** - opens in any browser; a folder arrives as a zip.
  - **upload_link** - a drop page for phone or PC; an existing name gets a numbered copy. Also `curl -T file "<url>/"`.
  - **fetch_url** - downloads a public URL into the share (Drive, Dropbox, GitHub releases). LAN addresses are refused.
- **Transfer archives** - password-protected 7z without an extension (`20261102-143015`), in `.001`, `.002` parts over 500 MB.
  - **unzip_transfer** - any part of a split set, into `<name>-extracted`. A password given here is used once and not saved.
  - **zip_transfer** - hides the file names too, with download links. Part size, 0 for never: `split_mb`.
  - **zip_password** - saves, forgets or checks the password, never shows it: `set`, `forget`, `status`.
- **Opengist** - text snippets on a self-hosted Opengist 1.14 or newer. Off until both `OPENGIST_` settings are set; nothing is deleted.
  - **list_gists** - newest first; `query` filters titles and descriptions of the newest 100.
  - **read_gist** - by id or web address, up to 100k characters.
  - **save_gist** - a new snippet, private unless `visibility` says otherwise.
  - **update_gist** - replaces the text at the same address; the old text stays under Revisions.

## Links

```
https://<hostname>
└── /files/<signed link>
```

- **Signed link** - never shows the token. Changing the token voids every link.
- **Lifetime** - 60 minutes, 7 days at most: `MCP_LINK_MINUTES`.
- **Public address** - without `MCP_PUBLIC_URL`, links work only on the LAN.
- **LAN address** - every link has one too, `lan_url`, which skips Cloudflare. In Docker, set `MCP_PRIVATE_URL` for it.
- **Size** - Cloudflare's free plan caps uploads at 100 MB per file; use the LAN address for larger ones.

## Deploy

```
compose
├── ports
├── MCP_TOKEN
├── MCP_PUBLIC_URL
├── MCP_PRIVATE_URL
└── volumes
```

- **ports** - change only the left number of `"<host port>:5001"`, then `MCP_PRIVATE_URL` and the Cloudflare Tunnel to match.
- **MCP_TOKEN** - from `openssl rand -hex 32`. Changing it changes the connector URL and voids every link.
- **volumes** - the folders Claude may see, inside `/share` (`:ro` for read-only), plus `/data`.
- **Update** - Watchtower picks up each new image. By hand: pull and redeploy.
- **Claude Code** - connects with `claude mcp add --transport http mcp-proxmox https://<hostname>/<TOKEN>/mcp`.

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
├── ZIPPER_PASSWORD
├── OPENGIST_URL
└── OPENGIST_TOKEN
```

- **MCP_TOKEN** - required, at least 16 characters.
- **MCP_ROOT** - the shared folder, `/share` in the image.
- **MCP_READ_ONLY** - `1` keeps only the tools that read, download links included.
- **MCP_NAME** - the server name Claude sees, `mcp-proxmox`.
- **MCP_TITLE** - the display name, `Proxmox`.
- **MCP_PUBLIC_URL** - the address in links, such as `https://files.example.com`.
- **MCP_PRIVATE_URL** - the LAN address in links: `http://<host-ip>:5001`, or a MagicDNS name.
- **MCP_LINK_MINUTES** - how long a link works, 60 by default.
- **MCP_UPLOAD_MAX_BYTES** - largest upload, 4 GiB by default.
- **MCP_FETCH_MAX_BYTES** - largest fetch_url download, 4 GiB by default.
- **MCP_EXTRACT_MAX_BYTES** - most that one archive may unpack, 4 GiB by default.
- **MCP_OCR_LANG** - the OCR language, `eng` by default.
- **MCP_INHERIT** - `0` leaves new files owned by root, instead of by their folder's owner.
- **MCP_PORT** - the port inside the container, 5001.
- **PUID and PGID** - the user the server runs as, root by default; another user limits it to what that user may change.
- **ZIPPER_CONFIG** - where the transfer-archive password is saved, `/data/zipper.json`.
- **ZIPPER_PASSWORD** - a fixed password instead of a saved one.
- **OPENGIST_URL** - the Opengist address, such as `https://gist.example.com`.
- **OPENGIST_TOKEN** - an Opengist access token with gist read and write scope.

## Permissions

```
/share
├── <folder>
└── <folder>:ro
```

- **Root** - the server can read and change every file in the share, whoever owns it.
- **New files** - take the owner and permissions of their folder, so the app or Samba users can still change them.
- **Replaced files** - keep their old owner and mode.
- **Read-only** - a `:ro` mount stays read-only.

## Image

```
ghcr.io/therepos/mcp-proxmox
├── 7-Zip
├── tesseract (English)
├── LibreOffice
└── openpyxl, pdfplumber, python-docx, python-pptx, reportlab
```

- **From source** - a missing program disables only the tool that needs it, which says so; 7z falls back to `py7zr`.
- **zipper.py** - a copy of `zipper/scripts/zipper.py` in `therepos/skills`; edit it there and copy it back.

## References

- [mcp-proxmox](../mcp-proxmox/README.md)
