# Isoxya Extensions

Community extensions for [Isoxya](https://github.com/Isoxya/desktop). Every
extension in this repository is a `.isy` file you can install from Isoxya's
Extensions page.

## Submit an extension

1. Build and test your `.isy` extension with Isoxya.
2. Fork this repository and add your file under `extensions/<id>/`, named
   `<id>-<version>.isy`. Use a lowercase id with letters, digits and underscores.
3. Add your extension to `index.json` with its id, name, version, author,
   description, file path, SHA-256 digest and size. `scripts/add_extension.py`
   can do the file copy and index entry for you; `scripts/validate_index.py`
   checks the result.
4. Open a pull request. Keep the id and version in the index identical to the
   ones inside the extension file.

Extensions are accepted under GPL-3.0-or-later or a compatible license. See
[COPYING](COPYING) for the license used by this repository.
