from __future__ import annotations

DARK_THEME_CSS = """
:root {
  color-scheme: dark;
  --jp-layout-color0: #09090B;
  --jp-layout-color1: #18181B;
  --jp-layout-color2: #27272A;
  --jp-layout-color3: #3F3F46;
  --jp-layout-color4: #52525B;
  --jp-ui-font-color0: #FAFAFA;
  --jp-ui-font-color1: #E4E4E7;
  --jp-ui-font-color2: #A1A1AA;
  --jp-ui-font-color3: #71717A;
  --jp-content-font-color0: #FAFAFA;
  --jp-content-font-color1: #E4E4E7;
  --jp-content-font-color2: #A1A1AA;
  --jp-content-font-color3: #71717A;
  --jp-content-link-color: #60A5FA;
  --jp-border-color0: #27272A;
  --jp-border-color1: #27272A;
  --jp-border-color2: #3F3F46;
  --jp-border-color3: #52525B;
  --jp-cell-editor-background: #18181B;
  --jp-cell-editor-border-color: #27272A;
  --jp-cell-editor-active-background: #18181B;
  --jp-cell-inprompt-font-color: #60A5FA;
  --jp-cell-outprompt-font-color: #FB923C;
  --jp-rendermime-table-row-background: #18181B;
  --jp-rendermime-table-row-hover-background: #27272A;
  --jp-mirror-editor-keyword-color: #C084FC;
  --jp-mirror-editor-string-color: #4ADE80;
  --jp-mirror-editor-number-color: #FB923C;
  --jp-mirror-editor-comment-color: #71717A;
  --jp-mirror-editor-variable-color: #E4E4E7;
  --jp-mirror-editor-operator-color: #93C5FD;
  --jp-mirror-editor-def-color: #60A5FA;
  --jp-mirror-editor-builtin-color: #38BDF8;
}

html, body, body.jp-Notebook {
  background-color: #09090B !important;
  color: #FAFAFA !important;
}

.jp-InputArea-editor {
  background: #18181B !important;
  border-color: #27272A !important;
}

.jp-RenderedHTMLCommon,
.jp-RenderedText,
.jp-RenderedText pre,
.jp-OutputArea-output pre {
  color: #E4E4E7 !important;
}

.jp-RenderedHTMLCommon code {
  background-color: #27272A !important;
  color: #FAFAFA !important;
  padding: 0.1em 0.35em;
  border-radius: 4px;
}

.jp-RenderedHTMLCommon table,
.jp-RenderedHTMLCommon th,
.jp-RenderedHTMLCommon td {
  border-color: #27272A !important;
  color: #E4E4E7 !important;
}

.jp-RenderedHTMLCommon thead th,
.jp-RenderedHTMLCommon tbody tr:nth-child(odd) {
  background-color: #18181B !important;
}

.jp-RenderedHTMLCommon tbody tr:nth-child(even) {
  background-color: #111114 !important;
}

.jp-RenderedImage img {
  background-color: #FFFFFF;
  border-radius: 8px;
  padding: 8px;
}

.highlight, .highlight pre {
  background: #18181B !important;
  color: #E4E4E7 !important;
}
.highlight .c, .highlight .c1, .highlight .cm, .highlight .ch { color: #71717A !important; }
.highlight .k, .highlight .kn, .highlight .kd, .highlight .kr, .highlight .ow { color: #C084FC !important; }
.highlight .s, .highlight .s1, .highlight .s2, .highlight .sa, .highlight .sb, .highlight .sd, .highlight .si { color: #4ADE80 !important; }
.highlight .mi, .highlight .mf, .highlight .mh, .highlight .mo, .highlight .mb { color: #FB923C !important; }
.highlight .nb, .highlight .bp { color: #38BDF8 !important; }
.highlight .nf, .highlight .fm, .highlight .nc, .highlight .nn { color: #60A5FA !important; }
.highlight .o, .highlight .p { color: #A1A1AA !important; }
.highlight .n { color: #E4E4E7 !important; }
"""

# Runs inside the notebook iframe. st.iframe renders HTML through srcdoc, which
# is same-origin with the app, so the script can read the parent app's CSS
# color-scheme and follow theme changes live. Switching themes in the app menu
# does not rerun the Streamlit script, so the server-side choice alone goes
# stale.
THEME_SYNC_SCRIPT = """<script id="streamlit-theme-sync">
(() => {
  const style = document.getElementById("streamlit-dark-theme");
  const apply = (dark) => {
    style.media = dark ? "all" : "not all";
    document.body.setAttribute("data-jp-theme-light", dark ? "false" : "true");
    document.body.setAttribute(
      "data-jp-theme-name",
      dark ? "JupyterLab Dark" : "JupyterLab Light",
    );
  };
  let parentDoc;
  try {
    parentDoc = window.parent.document;
  } catch (e) {
    return;
  }
  const sync = () => {
    const app = parentDoc.querySelector('[data-testid="stApp"]');
    if (!app) return;
    const dark = window.parent.getComputedStyle(app).colorScheme.includes("dark");
    if ((style.media === "all") !== dark) apply(dark);
  };
  const observer = new window.parent.MutationObserver(sync);
  observer.observe(parentDoc.body, {
    subtree: true,
    attributes: true,
    attributeFilter: ["class", "style"],
  });
  window.addEventListener("pagehide", () => observer.disconnect());
  sync();
})();
</script>"""


def theme_notebook_html(html: str, *, dark_mode: bool) -> str:
    """Adapt exported JupyterLab HTML to Streamlit's light or dark theme.

    The dark stylesheet is always included and toggled through its ``media``
    attribute, so the embedded script can switch themes without a rerun.
    ``dark_mode`` sets the initial state for the first paint.
    """
    themed = html
    if dark_mode:
        themed = themed.replace('data-jp-theme-light="true"', 'data-jp-theme-light="false"')
        themed = themed.replace(
            'data-jp-theme-name="JupyterLab Light"', 'data-jp-theme-name="JupyterLab Dark"'
        )

    media = "all" if dark_mode else "not all"
    style = f'<style id="streamlit-dark-theme" media="{media}">{DARK_THEME_CSS}</style>'

    head_close = themed.find("</head>")
    if head_close != -1:
        themed = f"{themed[:head_close]}{style}{themed[head_close:]}"
    else:
        themed = f"{style}{themed}"

    body_close = themed.rfind("</body>")
    if body_close != -1:
        return f"{themed[:body_close]}{THEME_SYNC_SCRIPT}{themed[body_close:]}"
    return f"{themed}{THEME_SYNC_SCRIPT}"
