import type { SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement>;

function IconBase(props: IconProps): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      fill="none"
      height="20"
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="1.8"
      viewBox="0 0 24 24"
      width="20"
      {...props}
    />
  );
}

export function UploadIcon(props: IconProps): JSX.Element {
  return (
    <IconBase {...props}>
      <path d="M12 16V4" />
      <path d="m7 9 5-5 5 5" />
      <path d="M5 20h14" />
    </IconBase>
  );
}

export function FileIcon(props: IconProps): JSX.Element {
  return (
    <IconBase {...props}>
      <path d="M7 3h7l5 5v13H7z" />
      <path d="M14 3v6h5" />
      <path d="M10 13h6" />
      <path d="M10 17h6" />
    </IconBase>
  );
}

export function DownloadIcon(props: IconProps): JSX.Element {
  return (
    <IconBase {...props}>
      <path d="M12 4v12" />
      <path d="m7 11 5 5 5-5" />
      <path d="M5 20h14" />
    </IconBase>
  );
}

export function RefreshIcon(props: IconProps): JSX.Element {
  return (
    <IconBase {...props}>
      <path d="M20 12a8 8 0 0 1-14.2 5" />
      <path d="M4 12A8 8 0 0 1 18.2 7" />
      <path d="M18 3v4h-4" />
      <path d="M6 21v-4h4" />
    </IconBase>
  );
}
