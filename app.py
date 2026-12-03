import streamlit as st

REPO_URL = "https://github.com/mssio/arti404-streamlit-real-estate"

# st.context.theme only updates on a rerun, and switching themes in the app
# menu does not rerun the script. The server picks the light or dark logo for
# the first paint; the browser script below swaps it on later theme changes.
THEME = "dark" if st.context.theme.type == "dark" else "light"

ABOUT_MD = f"""
![mss.io logo](app/static/about_logo_{THEME}.png)

### Seattle Home Price Predictor

Estimates residential home sale prices in Seattle with a trained **XGBoost**
regression model, alongside the full exploratory analysis notebook.

Powered by mss.io · [Source code]({REPO_URL})
"""

st.set_page_config(
    layout="wide",
    # Default tab icon; the script below swaps in the dark variant when the
    # browser itself is in dark mode.
    page_icon="static/favicon_light.png",
    menu_items={
        "Get help": REPO_URL,
        "Report a bug": f"{REPO_URL}/issues",
        "About": ABOUT_MD,
    },
)

pages = [
    st.Page(
        "app_pages/predictor.py",
        title="Price predictor",
        icon=":material/home_work:",
        url_path="predictor",
        default=True,
        help=(
            "Estimate Seattle residential home prices interactively using the "
            "trained XGBoost model and quick sample home presets."
        ),
    ),
    st.Page(
        "app_pages/notebook.py",
        title="Analysis notebook",
        icon=":material/menu_book:",
        url_path="notebook",
        help=(
            "Read the full exported Jupyter notebook covering exploratory data "
            "analysis, feature engineering, and model comparison."
        ),
    ),
    st.Page(
        REPO_URL,
        title="GitHub",
        icon=":material/code:",
        help="Open the source code repository on GitHub in a new tab.",
    ),
]

st.logo(f"static/logo_{THEME}.png", size="large")
# Swap every themed logo (top-left and About dialog) whenever the CSS
# color-scheme it renders with changes. The favicon instead follows the
# browser's own light/dark mode, because the tab bar is drawn in the
# browser's theme, not the app's. Files are served from ./static.
st.html(
    """
    <script>
    (() => {
      if (window.__themeLogoSwap) return;
      window.__themeLogoSwap = true;
      const themed = (name) => ({
        light: `app/static/${name}_light.png`,
        dark: `app/static/${name}_dark.png`,
      });
      const targets = [
        ["img.stLogo", themed("logo")],
        ['img[src*="about_logo_"]', themed("about_logo")],
      ];
      const sync = () => {
        // Read the theme from the app container: dialogs are portaled outside
        // it and don't inherit its color-scheme.
        const app = document.querySelector('[data-testid="stApp"]');
        if (!app) return;
        const scheme = getComputedStyle(app).colorScheme.includes("dark")
          ? "dark"
          : "light";
        for (const [selector, logos] of targets) {
          document.querySelectorAll(selector).forEach((img) => {
            if (img.getAttribute("src") !== logos[scheme]) {
              img.setAttribute("src", logos[scheme]);
            }
          });
        }
      };
      new MutationObserver(sync).observe(document.body, {
        subtree: true,
        childList: true,
        attributes: true,
        attributeFilter: ["class", "src", "style"],
      });
      sync();

      const browserDark = window.matchMedia("(prefers-color-scheme: dark)");
      const favicons = {
        light: "app/static/favicon_light.png",
        dark: "app/static/favicon_dark.png",
      };
      const syncFavicon = () => {
        const href = favicons[browserDark.matches ? "dark" : "light"];
        document.querySelectorAll('link[rel~="icon"]').forEach((link) => {
          if (link.getAttribute("href") !== href) link.setAttribute("href", href);
        });
      };
      browserDark.addEventListener("change", syncFavicon);
      // Streamlit re-sets the icon from page_icon on page changes; put ours back.
      new MutationObserver(syncFavicon).observe(document.head, {
        subtree: true,
        childList: true,
        attributes: true,
        attributeFilter: ["href"],
      });
      syncFavicon();
    })();
    </script>
    """,
    unsafe_allow_javascript=True,
)

page = st.navigation(pages, position="top")
page.run()
