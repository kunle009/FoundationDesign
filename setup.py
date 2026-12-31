from pathlib import Path

from setuptools import setup

project_dir = Path(__file__).parent
long_description = (project_dir / "README.md").read_text(encoding="utf-8")
requirements = (project_dir / "requirements.txt").read_text(encoding="utf-8").splitlines()

setup(
    # PyPI requires filenames to use the normalized (lowercase) project name.
    name="foundationdesign",
    packages=["FoundationDesign", "foundation_utils"],
    version="0.2.1",
    author="Kunle Yusuf",
    author_email="kunleyusuf858@gmail.com",
    description="A python module for structural analysis and design of different foundation types in accordance to the Eurocodes",
    url="https://github.com/kunle009/FoundationDesign",
    long_description=long_description,
    long_description_content_type="text/markdown",
    classifiers=[
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Programming Language :: Python :: 3.15",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.10",
    install_requires=requirements,
)
