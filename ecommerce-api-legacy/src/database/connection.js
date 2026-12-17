const sqlite3 = require('sqlite3');

/**
 * Abre o SQLite e expõe run/get/all com Promise.
 * A conexão é única (o banco é em memória) e o driver executa consultas em paralelo,
 * então toda unidade de trabalho passa por uma fila: `exclusive` para leituras
 * consistentes e `transaction` para gravações atômicas.
 */
function openDatabase(filename) {
    return new Promise((resolve, reject) => {
        const raw = new sqlite3.Database(filename, (err) => (err ? reject(err) : resolve(wrap(raw))));
    });
}

function wrap(raw) {
    let queue = Promise.resolve();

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

    function exclusive(work) {
        const result = queue.then(() => work());
        queue = result.catch(() => {});
        return result;
    }

    function transaction(work) {
        return exclusive(async () => {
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
    }

    const close = () => new Promise((resolve, reject) => {
        raw.close((err) => (err ? reject(err) : resolve()));
    });

    return { run, get, all, exclusive, transaction, close };
}

module.exports = { openDatabase };
