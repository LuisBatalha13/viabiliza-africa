export interface ManualVariable {
  symbol: string;
  meaning: string;
}

export interface ManualWorkedExample {
  title: string;
  inputs: string;
  steps: string[];
  result: string;
  interpretation: string;
}

export interface ManualTopic {
  id: string;
  title: string;
  formula: string;
  variables: ManualVariable[];
  worked_example: ManualWorkedExample;
  software_module: string;
  exam_trap: string;
}

export interface ManualChapter {
  id: string;
  code: string;
  title: string;
  subtitle: string;
  curriculum_alignment: string;
  summary: string;
  topics: ManualTopic[];
}

export interface ManualSyllabusWeek {
  week: string;
  theme: string;
  lab: string;
}

export interface AcademiaManualResponse {
  edition: string;
  language: "pt" | "en";
  title: string;
  subtitle: string;
  audience: string;
  alignment_badges: string[];
  chapters: ManualChapter[];
  syllabus_weeks: ManualSyllabusWeek[];
  bibliography: string[];
}
