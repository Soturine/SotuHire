import * as React from "react";

/** A box that scrolls sideways when its content does not fit, and only then takes keyboard focus. */
export function SideScroll({ children, ...props }: React.ComponentProps<"div">) {
  const box = React.useRef<HTMLDivElement>(null);
  const [scrolls, setScrolls] = React.useState(false);

  React.useEffect(() => {
    const element = box.current;
    if (!element || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() =>
      setScrolls(element.scrollWidth > element.clientWidth),
    );
    observer.observe(element);
    if (element.firstElementChild) observer.observe(element.firstElementChild);
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={box} tabIndex={scrolls ? 0 : undefined} {...props}>
      {children}
    </div>
  );
}
