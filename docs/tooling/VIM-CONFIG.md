# Vim/Neovim Config Additions

## LSP Setup

To enable Language Server Protocol (LSP) in Neovim, add the following to your `init.lua` file:
```vim
require('rust-tools')

local capabilities = vim.lsp.installed_servers_config
capabilities.lsp-config = {
  -- Add LSP server settings here
}

## Formatter Integration

For formatting, you can use `prettier` and `stylua` as follows:

### Prettier

```vim
require('plenary')
require('stylua')

function stylua_config()
  stylua.lint = true
  stylua.format = true
  -- stylua.config = { ... }  -- Optional settings
end
stylua_config()

vim.api.add_after({ "fmt" = { { "stylua" } } })

### StyLua

```vim
require('stylua')

-- Optional settings
-- stylua.config = { ... }

vim.api.add_after({ "stylua" })

### Autoformat on Save

Add the following to your `~/.config/neovim/autocmds.lua` file to autoformat on save:
```vim
local autocmd = vim.opt_which 'a'
autocmd.Add({ 'FileType' = 'filetype' })

function autocmds_config()
  autocmds.Add({
    {
      pattern = 'stylua',
      callback = function()
        require('stylua').format({ ... })  -- Optional settings
      end
    }
  })
end
autocmds_config()

Note: Replace `...` with your desired settings.
