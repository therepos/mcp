# mcp-proxmox

One folder on your server, open to Claude: files, office documents, PDFs, archives and download links.

## Usage

Copy [`compose.example.yml`](compose.example.yml), mount the folders Claude may see inside `/share` (`:ro` for
read-only), set `MCP_TOKEN` and `MCP_PUBLIC_URL`, then `docker compose up -d`. Connect it as
`https://<hostname>/<TOKEN>/mcp` (see the [main readme](../README.md#usage)).

## Tools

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
└── Transfer archives
```

1. **Browse:** list, tree, search names and contents, file info, disk usage.
2. **Read:** text files a page at a time, images, small binaries.
3. **Write:** write, create, move, copy and delete files and folders.
4. **Extract:** xlsx, docx, pptx and pdf as text, plus their embedded pictures; a PDF page as an image.
5. **Build:** a real xlsx (with native charts), docx, pptx or pdf from markdown or CSV, with a download link.
6. **Edit:** find and replace in docx and pptx, change cells or add a chart in xlsx, split, rotate and merge PDFs.
7. **Convert:** office files to PDF, OCR of scans and screenshots, zip and tar listing and extraction.
8. **Transfer:** signed download and upload links (the upload page works on a phone), and fetching a public URL
   into the share.
9. **Transfer archives:** password-protected 7z (split into 500 MB parts) packed and unpacked; the password is
   saved once.
10. **Read-only:** `MCP_READ_ONLY=1` keeps only the tools that read: Browse, Read, Extract, OCR, archive listing
    and download links.

## App

```
Docker host
└── mcp-proxmox
    ├── /share
    └── /data
        └── zipper.json
```

1. **`mcp-proxmox`:** the container, on port 5001. It runs as root, so it can change every file in `/share`.
2. **`/share`:** the folders Claude sees. Every path is jailed there. New files take the owner and permissions of
   the folder they land in.
3. **`zipper.json`:** the saved transfer-archive password (mode 600), never shown to Claude.

Every tool, setting and limit: [reference](../docs/mcp-proxmox.md).
