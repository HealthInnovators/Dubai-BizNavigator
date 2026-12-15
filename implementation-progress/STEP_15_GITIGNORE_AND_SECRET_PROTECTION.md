# Step 15 — ignore rules and tracked-file review

Root .gitignore previously omitted deployment dotenv variants, coverage XML, coverage shards and JavaScript coverage output. The updated rules cover dotenv variants and unignore example/template names, cover Python coverage output and limit JavaScript coverage directory rules to the two applications. Existing tool-cache rules remain sufficient.

All 16 git check-ignore --no-index -q probes matched expectations. Exit 0 for .env.production, backend staging dotenv, frontend production-local dotenv, .coverage.worker, backend coverage.xml, frontend coverage/lcov.info and marketing coverage/index.html. Exit 1 for both tracked .env.example files, a deployment template, uv and npm locks, config source, regression test, migration module and documentation.

git ls-files -ci --exclude-standard returned no tracked ignored files. Tracked sensitive-name candidates were two examples, the secrets integration module and the Kubernetes external-secret reference. A filename-only grep for selected token/key signatures found no matches. Reviewed configuration contains development defaults and external references. No actual production credential was identified. These checks cover the current tree and selected signatures. They do not establish historical or exhaustive secret absence. No tracked file was removed and history was untouched.
