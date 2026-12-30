import type { ReactElement } from "react";

const THEME_SCRIPT = `(function(){try{var t=localStorage.getItem("bastionary_mail_theme");if(t!=="light"&&t!=="dark"){t="dark";}document.documentElement.setAttribute("data-theme",t);}catch(e){document.documentElement.setAttribute("data-theme","dark");}})();`;

export default function ThemeScript({ nonce }: { nonce?: string }): ReactElement {
  return (
    <script
      nonce={nonce}
      // biome-ignore lint/security/noDangerouslySetInnerHtml: trusted inline theme bootstrap to avoid flash of wrong theme
      dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }}
    />
  );
}
