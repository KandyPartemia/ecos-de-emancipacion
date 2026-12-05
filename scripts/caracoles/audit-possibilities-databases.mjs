import assert from 'node:assert/strict';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';

const bases = new URL('../../tmp/possibilities-databases/', import.meta.url);
const bundles = new URL('../../public/caracoles/data/curricular-development/', import.meta.url);
const read = path => JSON.parse(readFileSync(path, 'utf8'));
const normalize = value => String(value ?? '').normalize('NFD').replace(/\p{M}/gu, '')
  .toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
const counts = { DHC: 18, ENS: 36, LEN: 45, SyPC: 45 };
const projects = new Map();
for (const file of readdirSync(bundles).filter(file => /^grade-[123]-.*-ppa-\d+\.json$/.test(file))) {
  const bundle = read(new URL(file, bundles));
  for (const pa of bundle.development.academicProjects) {
    projects.set(JSON.stringify([String(bundle.grade), normalize(bundle.field), Number(pa.academicProjectNumber)]), pa);
  }
}

const report = [];
for (const file of readdirSync(bases).filter(file => /^POS_.*\.json$/.test(file))) {
  const { grade, field, records, warnings } = read(new URL(file, bases));
  const expected = counts[file.split('_')[1]];
  assert.equal(records.length, expected, file);
  assert.deepEqual(records.map(row => row.academicProjectNumber).sort((a,b) => a-b),
    Array.from({ length: expected }, (_, i) => i + 1), file);
  const candidates = [];
  for (const row of records) {
    assert.deepEqual(row.columnEvidence.map(page => page.page), row.possibilitiesPages, file);
    const pa = projects.get(JSON.stringify([grade, normalize(field), row.academicProjectNumber]));
    assert.ok(pa, `${file} PA${row.academicProjectNumber}`);
    const existing = pa.sourcePages?.conceptBook ?? [];
    for (const reading of row.conceptBook) {
      if (existing.some(item => normalize(item.topicTitle) === normalize(reading.title))) continue;
      candidates.push({
        pa: row.academicProjectNumber, column: row.column, tablePages: row.possibilitiesPages,
        extractedTitle: reading.title, sourcePages: reading.pagesLabel,
        currentTitles: existing.map(item => item.topicTitle),
      });
    }
  }
  report.push({ file, projects: records.length,
    multiPageProjects: records.filter(row => row.possibilitiesPages.length > 1).length,
    warnings, candidates });
}
assert.equal(report.length, 12);
writeFileSync(new URL('audit.json', bases), JSON.stringify(report, null, 2) + '\n');
console.table(report.map(({ file, projects, multiPageProjects, warnings, candidates }) =>
  ({ file, projects, multiPageProjects, warnings: warnings.length, titleCandidates: candidates.length })));
