# Localizing Bastionary

## String ID Convention

Bastionary follows a specific convention for naming strings for easier translation and localization.

- **Format:** `string_id` (e.g., `app_name`, `menu_item`, `button_label`)
- **Prefix:** `bsti_` (e.g., `bsti_app_name`, `bsti_menu_item`, `bsti_button_label`)
- **Language codes:** Language codes follow the ISO 639-1 standard (e.g., `en`, `fr`, `de`)

## Translator Notes

- **Translation Notes:** If you need to add any specific notes or comments for the translators, please use the following format:

    ```markdown
## Translator Notes

*   Note to translators: [Insert note here]

    For example:

    ```markdown
## Translator Notes

*   Please use the correct regional dialect when translating menu items that vary across regions (e.g., 'Menu Item' for US and 'Menu item' for UK).

- **Plural Forms:**

    *   In English, the following forms are used for pluralization:
        ```
            1.  For most cases, use the singular form (e.g., `app_name` remains as is for both singular and plural forms)
            2.  For numbers, use the correct plural form based on the language (e.g., `1 item`, `2 items`, `no items`)
            3.  For other quantities, use the singular form for most cases and specify the quantity in parentheses (e.g., `2 menu items` or `2 days`)

- **Gender-Neutral Rewriting:**

    *   Use gender-neutral language whenever possible, avoiding gender-specific terms or pronouns.

## Example

## Localizing Menu Items

*   `bsti_menu_item_1` (Menu Item)
*   `bsti_menu_item_2` (Menu Item)
*   `bsti_menu_item_3` (Menu Item)

Please follow these guidelines to ensure consistent and accurate translation of the application. If you have any questions or need further clarification, please don't hesitate to ask.
