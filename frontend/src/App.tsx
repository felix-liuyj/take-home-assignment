import { AppHeader } from "./components/AppHeader";
import { StatusPanel } from "./components/StatusPanel";
import { UploadPanel } from "./components/UploadPanel";
import { useReportJob } from "./hooks/useReportJob";

export function App(): JSX.Element {
  const jobState = useReportJob();
  return (
    <main className="app-shell">
      <AppHeader />
      <section className="workspace">
        <UploadPanel
          canSubmit={jobState.canSubmit}
          dataFile={jobState.dataFile}
          errorMessage={jobState.errorMessage}
          instructions={jobState.instructions}
          isSubmitting={jobState.isSubmitting}
          onDataFileChange={jobState.setDataFile}
          onInstructionsChange={jobState.setInstructions}
          onSubmit={jobState.handleSubmit}
          onTemplateFileChange={jobState.setTemplateFile}
          templateFile={jobState.templateFile}
        />
        <StatusPanel job={jobState.job} onRefresh={jobState.refreshStatus} statusSteps={jobState.statusSteps} />
      </section>
    </main>
  );
}
