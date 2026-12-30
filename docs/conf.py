# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
import os
import sys

sys.path.insert(0, os.path.abspath("../"))

import sphinx_rtd_theme

project = "FoundationDesign"
copyright = "2024, Kunle Yusuf"
author = "Kunle Yusuf"
release = "0.2.0"

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
]

# Show the "Methods" lists in class docstrings as plain lists. The methods are
# documented in full in docstrings.rst, so indexing them here duplicates them.
napoleon_custom_sections = ["Methods"]

templates_path = ["_templates"]
# theory.rst is empty. Remove it from this list and add it to index.rst once written.
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "theory.rst"]


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
