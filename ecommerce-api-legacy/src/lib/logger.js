const util = require('node:util');

const LEVELS = { error: 0, warn: 1, info: 2, debug: 3 };

function createLogger(level = 'info') {
    const maxLevel = LEVELS[level] ?? LEVELS.info;

    const write = (name) => (...args) => {
        if (LEVELS[name] > maxLevel) return;
        const line = `[${new Date().toISOString()}] ${name.toUpperCase()} ${util.format(...args)}\n`;
        (LEVELS[name] <= LEVELS.warn ? process.stderr : process.stdout).write(line);
    };

    return { error: write('error'), warn: write('warn'), info: write('info'), debug: write('debug') };
}

module.exports = { createLogger };
