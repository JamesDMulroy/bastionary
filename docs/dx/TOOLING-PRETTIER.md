# Tooling Prettier

## Configuration

### `prettier.config.js`

```javascript
printWidth: 120
tabWidth: 2
singleQuotes: true
proseWrap: 'auto'

### `.drift.yml`

```yaml
version: 1
stages:
  - main
  - dev
  - staging
  - production

### `.drift-policy.yml`

```yaml
stages:
  main:
    - branch: main
      environment: development
  dev:
    - branch: dev
      environment: development
  staging:
    - branch: staging
      environment: staging
  production:
    - branch: production
      environment: production

### `.pre-commit-msg`

```bash
#!/bin/bash

echo "Commit message:"
read -r commit_message
echo "Commit message: $commit_message"
git add .
git commit -am "$commit_message"

### `.pre-commit` hook

```bash
#!/bin/bash

# Run prettier and lint
./node_modules/.bin/prettier --write src/
./node_modules/.bin/prettier --list-options

# Run drift and lint
drift lint --stages=main,dev,staging,production

# Run git add and commit
git add .
git commit -am "Automated commit"
