Here is the requested Markdown file:
# Asset Versioning

Asset versioning is a mechanism that ensures that assets are not overwritten when updating the application or its dependencies.
## Overview

To enable asset versioning, add the following lines to your `config/application.rb`:
```ruby
module MyApplication
  class Application
    class Configuration
      config.assets.version = '1'
    end
  end
end

## Configuration

### Asset Versioning Configuration

Asset versioning can be configured using the following options:

* `assets.version`: The version number to use for the assets.
* `assets.digest`: Enable or disable asset digesting.

## Usage

When asset versioning is enabled, the following will be performed:

* The asset files will be stored with a hash of their content.
* The asset files will not be overwritten when updating the application or its dependencies.
* The `assets.version` will be updated when the application or its dependencies are updated.

## Implementation

To implement asset versioning, the following steps are required:

1. Store the asset files with a hash of their content.
2. Use the hash as the asset file name.
3. Update the `assets.version` when the application or its dependencies are updated.

## Examples

### Example 1: Basic Usage

Asset versioning can be used in the following way:

* Store the asset files in `public/assets/versions/1/`.
* Use the `public/assets/versions/1/` directory as the asset directory.

### Example 2: Digest

Asset versioning can be used with digesting as well:

* Store the asset files with a digest.
* Use the `public/assets/versions/1/` directory as the asset directory.

## Notes

* Asset versioning is not enabled by default.
* Asset versioning can be disabled by setting `assets.version` to `nil`.
* The `assets.version` should be updated when the application or its dependencies are updated.
