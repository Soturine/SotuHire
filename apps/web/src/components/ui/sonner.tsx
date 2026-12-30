import { Toaster as Sonner } from "sonner";

type ToasterProps = React.ComponentProps<typeof Sonner>;

const Toaster = ({ ...props }: ToasterProps) => {
  return (
    <Sonner
      className="toaster group font-sans!"
      style={
        {
          "--success-text": "var(--success-strong)",
          "--error-text": "var(--destructive-strong)",
          "--warning-text": "var(--warning-strong)",
          "--success-bg": "var(--card)",
          "--error-bg": "var(--card)",
          "--warning-bg": "var(--card)",
          "--info-bg": "var(--card)",
          "--info-text": "var(--foreground)",
          "--success-border": "var(--border)",
          "--error-border": "var(--border)",
          "--warning-border": "var(--border)",
          "--info-border": "var(--border)",
        } as React.CSSProperties
      }
      toastOptions={{
        classNames: {
          toast:
            "group toast group-[.toaster]:bg-card group-[.toaster]:text-foreground group-[.toaster]:border-border group-[.toaster]:shadow-lg",
          description: "group-[.toast]:text-muted-foreground",
          actionButton: "group-[.toast]:bg-primary group-[.toast]:text-primary-foreground",
          cancelButton: "group-[.toast]:bg-muted group-[.toast]:text-muted-foreground",
        },
      }}
      {...props}
    />
  );
};

export { Toaster };
