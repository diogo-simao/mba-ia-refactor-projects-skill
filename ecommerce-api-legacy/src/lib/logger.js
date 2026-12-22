const LEVELS = { debug: 10, info: 20, warn: 30, error: 40 };

function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;

    const write = (name, stream) => (message, detail) => {
        if (LEVELS[name] < threshold) return;
        const line = `[${new Date().toISOString()}] ${name.toUpperCase()} ${message}`;
        if (detail === undefined) stream(line);
        else stream(line, detail instanceof Error ? detail.stack : detail);
    };

    return {
        debug: write('debug', console.log),
        info: write('info', console.log),
        warn: write('warn', console.warn),
        error: write('error', console.error),
    };
}

module.exports = { createLogger };
