interface FileInputProps {
  accept: string;
  file: File | null;
  label: string;
  name: string;
  onChange: (file: File | null) => void;
}

export function FileInput({ accept, file, label, name, onChange }: FileInputProps): JSX.Element {
  return (
    <label className={`file-field${file ? " selected" : ""}`}>
      <span>{label}</span>
      <input
        accept={accept}
        name={name}
        onChange={(event) => onChange(event.target.files?.[0] ?? null)}
        type="file"
      />
      <strong>
        <span>{file?.name ?? "选择文件"}</span>
        <small>{file ? "已选择" : accept}</small>
      </strong>
    </label>
  );
}
