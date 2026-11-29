const write = (stream, level, msg) => stream.write(`[${level}] ${msg}\n`);

const logger = {
    info: (msg) => write(process.stdout, 'INFO', msg),
    warn: (msg) => write(process.stderr, 'WARN', msg),
    error: (msg) => write(process.stderr, 'ERROR', msg),
};

module.exports = logger;
