// Inteiro não negativo seguro, vindo como número ou texto numérico; null se inválido.
function parseSafeInt(value) {
    if (typeof value !== 'number' && typeof value !== 'string') return null;
    const parsed = /^\d+$/.test(value) ? Number(value) : NaN;
    return Number.isSafeInteger(parsed) ? parsed : null;
}

module.exports = { parseSafeInt };
