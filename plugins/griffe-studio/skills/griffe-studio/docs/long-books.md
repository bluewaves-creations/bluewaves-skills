# Long books

A book is a `report` with many sections, in one `document.md`. Nothing else changes: the same check, the same build.

## What to expect

A book of 200 pages on A4 (some 52,000 words, 60 tables and record lists, 60 notes, 20 drawings) is checked in under a second and built, read back and measured in about 15 seconds on a laptop. The PDF is about 1.5 MB without photographs, and the build takes some 600 MB of memory. Each further format costs the same again; `--formats a4` builds one alone while you write.

## How to write one

- **One section, one `divider`.** Eight to fifteen pages a section read well. Inside, `##` opens a chapter and `###` a part of it.
- **The contents list the sections**, with their true pages, over as many pages as they take, and nothing under them: give each section a title that says what it holds. Each `divider` may add a `lead` for the reader who opens the book there.
- **Keep the body in stretches of half a page or more.** Every block starts a page; a book of many blocks and little text is a book of half-empty pages.
- **A long table runs over as many pages as it needs**, its head on each. A `table` page holds 200 rows; a longer register belongs in a spreadsheet.
- **Point to things by name**, never by page or by number: a figure and a table have a title, and a section has its own.
- **One divider design** for the whole book, and at most one `statement` and one `image` a section.
- **Notes are lettered by the build.** Give each its own label, for example the section and a number (`[^3-2]`).

## While you work

- Build one format, and look at the preview of the whole book, a sheet of small pages, before any detail.
- Several authors? Each writes sections of the same file. Two versions of it compare with `core/text.py`.
- A page the build calls thin at the end of a section is often right in a book. Accept it with `thin: <why>` on the block before the text, and the list stays short enough to read.

## What a book does not have

No index, no list of figures, no numbered headings, and one language a book. When a contract asks for one of them, say so to the reader who asked, and give the list as an `appendix`.
