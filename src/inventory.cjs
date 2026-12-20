// Use with playwright test --list --reporter=./inventory.cjs
// SHARDCHECK_SUITE adds source files and available project names for one job.
const fs = require('node:fs');
const { relative } = require('node:path');

module.exports = class InventoryReporter {
  printsToStdio() { return true; }

  onBegin(config, suite) {
    this.sharded = Boolean(config.shard);
    const tests = suite.allTests();
    this.tests = tests.map(test => test.id);
    this.job = process.env.SHARDCHECK_SUITE;
    if (this.job !== undefined) {
      const selected = suite.suites.filter(project => project.suites.length);
      const files = selected.flatMap(project => project.suites)
        .map(file => file.location?.file && relative(config.rootDir, file.location.file));
      if (!/^[^/\\:*?"<>|\[\]\x00-\x1f]+\.zip$/.test(this.job) ||
          !files.length || files.some(file => !file)) {
        console.error('SHARDCHECK_SUITE requires an exact .zip name and file suites.');
        this.failed = true;
      }
      this.files = [...new Set(files)].sort();
      // A project constraint must cover every selected project in the ZIP.
      const names = selected.map(project => project.project()?.name);
      if (names.length && names.every(name => name?.trim() && !name.includes('\0'))) {
        this.projects = [...new Set(names)].sort();
      }
    }
    this.lookup = process.env.SHARDCHECK_FIND_ID;
    if (this.lookup !== undefined) {
      const match = tests.find(test => test.id === this.lookup);
      if (match) this.info = {
        file: relative(config.rootDir, match.location.file),
        line: match.location.line,
        title: match.titlePath().filter(Boolean),
      };
    }
  }

  onError(error) {
    this.failed = true;
    console.error(error.message || 'Playwright discovery failed');
  }

  async onEnd(result) {
    if (this.failed || result.status !== 'passed' || this.sharded || !this.tests?.length) {
      console.error('Inventory requires successful unsharded discovery of at least one test.');
      return { status: 'failed' };
    }
    if (new Set(this.tests).size !== this.tests.length) {
      console.error('Discovery produced duplicate test IDs. Check test titles, project names and repeat settings.');
      return { status: 'failed' };
    }
    const path = process.env.SHARDCHECK_INVENTORY;
    if (this.lookup !== undefined) {
      const writing = path !== undefined || this.job !== undefined;
      if (writing || !this.info) {
        console.error(writing
          ? 'Unset SHARDCHECK_INVENTORY and SHARDCHECK_SUITE for lookup.'
          : 'Test ID not found. Check the project, selection and revision.');
        return { status: 'failed' };
      }
      console.log(JSON.stringify(this.info));
      return;
    }
    const plan = this.job === undefined
      ? { version: 1, tests: this.tests }
      : { version: 1, suites: { [this.job]: this.files }, tests: { [this.job]: this.tests } };
    if (this.projects) plan.projects = { [this.job]: this.projects };
    const data = JSON.stringify(plan) + '\n';
    if (path === undefined) {
      process.stdout.write(data);
      return;
    }
    try {
      fs.writeFileSync(path, data, { flag: 'wx' });
    } catch (error) {
      // Older Playwright versions can swallow errors thrown by reporters.
      console.error('Cannot create a new inventory file:', error.code || 'write failed');
      return { status: 'failed' };
    }
  }
};
