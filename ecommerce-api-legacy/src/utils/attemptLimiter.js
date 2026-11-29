const MAX_TRACKED_KEYS = 10000;

// Contador de falhas em memória, janela fixa a partir da primeira falha de cada chave.
// shortcut: estado por processo, então com várias instâncias o limite vale por instância; use um store compartilhado (ex.: Redis) ao escalar.
class AttemptLimiter {
    constructor({ windowMs, maxTracked = MAX_TRACKED_KEYS, now = Date.now }) {
        Object.assign(this, { windowMs, maxTracked, now });
        this.entries = new Map();
    }

    count(key) {
        const entry = this.entries.get(key);
        if (!entry) return 0;
        if (entry.resetAt <= this.now()) {
            this.entries.delete(key);
            return 0;
        }
        return entry.count;
    }

    fail(key) {
        const entry = this.entries.get(key);
        const live = this.count(key) > 0;
        this.entries.set(key, { count: this.count(key) + 1, resetAt: live ? entry.resetAt : this.now() + this.windowMs });
        this.#trim();
    }

    reset(key) { this.entries.delete(key); }

    // Limita a memória: descarta expiradas e, se ainda passar do teto, as mais antigas.
    #trim() {
        if (this.entries.size <= this.maxTracked) return;
        const nowMs = this.now();
        for (const [key, entry] of this.entries) if (entry.resetAt <= nowMs) this.entries.delete(key);
        for (const key of this.entries.keys()) {
            if (this.entries.size <= this.maxTracked) break;
            this.entries.delete(key);
        }
    }
}

module.exports = AttemptLimiter;
