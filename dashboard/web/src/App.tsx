import { HashRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { CaseStudies } from "./pages/CaseStudies";
import { Classification } from "./pages/Classification";
import { CommandCenter } from "./pages/CommandCenter";
import { ConfigPlayground } from "./pages/ConfigPlayground";
import { DivergenceLab } from "./pages/DivergenceLab";
import { TimeMachine } from "./pages/TimeMachine";
import { ImpactGraph } from "./pages/ImpactGraph";
import { Lifecycle } from "./pages/Lifecycle";
import { Maintenance } from "./pages/Maintenance";
import { Pipeline } from "./pages/Pipeline";
import { Predictor } from "./pages/Predictor";
import { RepoAnalyzer } from "./pages/RepoAnalyzer";
import { AnnotationStudio } from "./pages/AnnotationStudio";
import { Statistics } from "./pages/Statistics";
import { useData } from "./useData";

export default function App() {
  const { data, error } = useData();

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg">
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-8 text-center">
          <h1 className="text-lg font-bold text-rose-800">Failed to load data</h1>
          <p className="mt-2 text-sm text-rose-600">{error}</p>
          <p className="mt-3 text-xs text-muted">
            Run <code className="rounded bg-rose-100 px-1.5 py-0.5">python dashboard/export_data.py</code> first.
          </p>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg">
        <div className="text-center">
          <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-teal border-t-transparent" />
          <p className="mt-4 text-sm text-muted">Loading pipeline data...</p>
        </div>
      </div>
    );
  }

  return (
    <HashRouter>
      <Layout runId={data.run_id} repoId={data.repo_id}>
        <Routes>
          <Route path="/" element={<CommandCenter data={data} />} />
          <Route path="/pipeline" element={<Pipeline data={data} />} />
          <Route path="/divergences" element={<DivergenceLab data={data} />} />
          <Route path="/lifecycle" element={<Lifecycle data={data} />} />
          <Route path="/maintenance" element={<Maintenance data={data} />} />
          <Route path="/classification" element={<Classification data={data} />} />
          <Route path="/statistics" element={<Statistics data={data} />} />
          <Route path="/case-studies" element={<CaseStudies data={data} />} />
          <Route path="/impact" element={<ImpactGraph data={data} />} />
          <Route path="/predictor" element={<Predictor data={data} />} />
          <Route path="/annotations" element={<AnnotationStudio data={data} />} />
          <Route path="/analyze" element={<RepoAnalyzer data={data} />} />
          <Route path="/playground" element={<ConfigPlayground data={data} />} />
          <Route path="/time-machine" element={<TimeMachine data={data} />} />
        </Routes>
      </Layout>
    </HashRouter>
  );
}
