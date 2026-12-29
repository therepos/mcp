## Usage

Opens one folder on the server to Claude: files, office documents, PDFs, archives and download links.

## Structure

```
Proxmox
├── Browse
├── Read
├── Write
├── Extract
├── Build
├── Edit
├── Convert
├── Transfer
├── Transfer archives
└── Opengist
```

- **Browse** - list folders, search names and contents, disk usage.
- **Read** - text files, images and small binaries.
- **Write** - write, create, move, copy and delete.
- **Extract** - text and pictures out of xlsx, docx, pptx and pdf.
- **Build** - a real xlsx (with charts), docx, pptx or pdf, with a download link.
- **Edit** - find and replace in docx and pptx, cells and charts in xlsx, pages in a PDF.
- **Convert** - office files to PDF, OCR of scans, zip and tar.
- **Transfer** - download and upload links (upload works from a phone), and fetching a public URL.
- **Transfer archives** - password-protected 7z, split into 500 MB parts; the password is saved once.
- **Opengist** - posts commands and notes to your own Opengist, to copy on another machine; off until set up.

## Setup

1. Copy `mcp-proxmox.env` to `.env` and fill in the required part, then `docker compose -f compose.example.yml up -d`.
2. Point a Cloudflare Tunnel hostname at `http://<host-ip>:5001`.
3. In Claude > Settings > Connectors, add a custom connector: `https://<hostname>/<TOKEN>/mcp`.

## App

```
Docker host
└── mcp-proxmox
    ├── /share
    └── /data
        └── zipper.json
```

- **mcp-proxmox** - the container, on port 5001. Anyone with the connector URL has access.
  - **share** - the folders Claude sees, and nothing outside them. Mount only what it needs, `:ro` unless it must write.
  - **data** - `zipper.json`, the saved transfer-archive password, never shown to Claude.

## References

- [Every tool, setting and limit](../docs/mcp-proxmox.md)
