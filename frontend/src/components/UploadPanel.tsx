import type { FormEvent } from "react";

import { UploadIcon } from "../icons";
import { FileInput } from "./FileInput";

interface UploadPanelProps {
  canSubmit: boolean;
  dataFile: File | null;
  errorMessage: string;
  instructions: string;
  isSubmitting: boolean;
  onDataFileChange: (file: File | null) => void;
  onInstructionsChange: (value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onTemplateFileChange: (file: File | null) => void;
  templateFile: File | null;
}

export function UploadPanel(props: UploadPanelProps): JSX.Element {
  return (
    <form className="upload-panel" onSubmit={props.onSubmit}>
      <PanelHeading />
      <FileInput accept=".docx" file={props.templateFile} label="报告模板" name="template" onChange={props.onTemplateFileChange} />
      <FileInput accept=".csv" file={props.dataFile} label="交易数据" name="data" onChange={props.onDataFileChange} />
      <InstructionField onChange={props.onInstructionsChange} value={props.instructions} />
      <SubmitButton canSubmit={props.canSubmit} isSubmitting={props.isSubmitting} />
      {props.errorMessage ? <p className="error-text">{props.errorMessage}</p> : null}
    </form>
  );
}

function PanelHeading(): JSX.Element {
  return (
    <div className="panel-heading">
      <UploadIcon />
      <h2>上传任务</h2>
    </div>
  );
}

function InstructionField(props: { onChange: (value: string) => void; value: string }): JSX.Element {
  return (
    <label className="field">
      <span>处理指令</span>
      <textarea
        onChange={(event) => props.onChange(event.target.value)}
        placeholder="例如：重点关注优惠与长时停车"
        rows={5}
        value={props.value}
      />
    </label>
  );
}

function SubmitButton(props: { canSubmit: boolean; isSubmitting: boolean }): JSX.Element {
  return (
    <button className="primary-button" disabled={!props.canSubmit} type="submit">
      <UploadIcon />
      {props.isSubmitting ? "提交中" : "开始生成"}
    </button>
  );
}
