// Single logging point: one line per event, level prefix, stdout for info and stderr for problems.
const write = (stream, level, msg) => stream.write(`[${level}] ${msg}\n`);

const logger = {
    info: (msg) => write(process.stdout, 'INFO', msg),
    warn: (msg) => write(process.stderr, 'WARN', msg),
    error: (msg) => write(process.stderr, 'ERROR', msg),
};

module.exports = logger;
