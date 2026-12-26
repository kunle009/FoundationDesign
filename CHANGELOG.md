# Changelog

## 0.1.3 - 2026-12-26

### Compatibility

- Dropped Python 3.8 and 3.9 support. Python 3.10 is now the minimum supported
  version.
- Expanded continuous integration coverage through Python 3.15.

### Validation and analysis fixes

- Reject NaN and infinite numeric inputs before they can enter foundation
  calculations, while continuing to allow zero vertical loads.
- Raise a clear error when eccentricity is requested with zero total vertical
  force.
- Validate that column footprints remain inside footing edges. Combined footing
  columns must also leave a positive gap.
- Validate inputs before updating object state, so failed updates do not leave
  partially changed analysis objects.

### Documentation and packaging

- Corrected unit descriptions and expanded parameter and return-value
  documentation.
- Made setup metadata read README and requirements files relative to `setup.py`.
- Normalized the distribution name to lowercase so PyPI accepts the generated
  release filenames.
- Removed the obsolete draft-PDF GitHub Actions workflow.
- Updated package metadata, README, and Sphinx release version to 0.1.3.

### Tests

- Added coverage for finite numeric validation, footprint boundaries, combined
  column spacing, zero-load eccentricity, and failed-update state preservation.
- Updated test dependencies to use the package's runtime requirements and test
  against Python 3.10 through 3.15.
