const sqlite3 = require('sqlite3');

function wrapDatabase(raw) {
    const run = (sql, params = []) => new Promise((resolve, reject) => {
        raw.run(sql, params, function onRun(err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });
    const get = (sql, params = []) => new Promise((resolve, reject) => {
        raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
    const all = (sql, params = []) => new Promise((resolve, reject) => {
        raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    // Conexão única (exigida pelo banco em memória): toda operação de escrita passa por esta
    // fila, para que duas requisições nunca entrem na mesma transação.
    let queue = Promise.resolve();
    const transaction = (work) => {
        const result = queue.then(async () => {
            await run('BEGIN IMMEDIATE');
            try {
                const value = await work();
                await run('COMMIT');
                return value;
            } catch (error) {
                await run('ROLLBACK').catch(() => {});
                throw error;
            }
        });
        queue = result.catch(() => {});
        return result;
    };

    const close = () => new Promise((resolve, reject) => raw.close((err) => (err ? reject(err) : resolve())));

    return { run, get, all, transaction, close };
}

function openDatabase(path) {
    return new Promise((resolve, reject) => {
        const raw = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(wrapDatabase(raw))));
    });
}

module.exports = { openDatabase };
