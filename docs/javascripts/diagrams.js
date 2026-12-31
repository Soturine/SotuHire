// Only on pages with a diagram, before the theme's own script. The theme would fetch Mermaid from
// unpkg.com; finding one already here, it does not. This one brings the site's own copy when the
// first diagram is drawn. If the copy does not come, the diagram's text stays on the page.
{
  const copy = new URL(
    "../assets/mermaid/mermaid.min.js",
    document.currentScript.src,
  );
  let options;
  let ready;
  const load = () =>
    new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = copy;
      script.onload = () => resolve(window.mermaid.initialize(options));
      script.onerror = () => reject(new Error("mermaid.min.js"));
      document.head.append(script);
    });
  window.mermaid = {
    initialize: (given) => {
      options = given;
    },
    render: async (...diagram) => {
      await (ready ??= load());
      return window.mermaid.render(...diagram);
    },
  };
}
