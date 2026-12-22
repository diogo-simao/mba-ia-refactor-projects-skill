const isNonEmptyString = (value) => typeof value === 'string' && value.length > 0;

// Id vindo do corpo ou da URL: inteiro positivo, como número ou texto só com dígitos. Outro valor vira null.
function toId(value) {
    if (Number.isInteger(value) && value > 0) return value;
    if (typeof value === 'string' && /^[1-9]\d*$/.test(value)) return Number(value);
    return null;
}

module.exports = { isNonEmptyString, toId };
