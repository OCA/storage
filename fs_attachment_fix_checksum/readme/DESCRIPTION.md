Fill the empty checksum of the attachments stored in a filesystem storage.

Attachments without checksum are ignored by `fs_attachment` when their files
are moved to another directory depth. This module gives them a checksum
without reading the files: the filename when it has the format of a checksum
(SHA-1 in hexadecimal), else the SHA-1 of the filename.
