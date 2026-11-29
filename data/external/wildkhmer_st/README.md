# WildKhmerST dataset location

This directory is a local workspace for the WildKhmerST benchmark. The
repository does not include dataset images or annotations. Obtain them from
the authors or official source and follow the dataset's listed CC BY-NC-ND 4.0
license and any accompanying terms. In particular, do not use the data
commercially or distribute modified copies; verify permissions before
redistributing original materials. Keep any downloaded data out of public
commits unless you have confirmed that redistribution is permitted.

Suggested local organization:

- `images/`: original benchmark images
- `annotations/`: original annotations and any local conversion manifests

For the generic evaluation helper in this repository, prepare an UTF-8 CSV
manifest with columns `image,text`, containing one image filename and its
transcription per row. Keep the original annotations unchanged; store a
converted manifest separately and record its provenance.
