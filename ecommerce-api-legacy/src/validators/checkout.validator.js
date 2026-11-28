const { ValidationError } = require('../errors');

const MAX_NAME_LENGTH = 255;
const MAX_EMAIL_LENGTH = 254;
const MAX_PASSWORD_LENGTH = 1024;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+$/;
const CARD_PATTERN = /^\d{4,19}$/;
const ID_PATTERN = /^\d+$/;

const isText = (value, maxLength) => typeof value === 'string' && value.length <= maxLength;

// c_id aceita inteiro positivo, como número ou como texto numérico.
function parseCourseId(value) {
    const isNumeric = (typeof value === 'number' && Number.isSafeInteger(value))
        || (typeof value === 'string' && ID_PATTERN.test(value));
    const id = isNumeric ? Number(value) : 0;
    return id > 0 && Number.isSafeInteger(id) ? id : null;
}

function parseCheckoutInput(body = {}) {
    const { usr, eml, pwd, c_id: rawCourseId, card } = body;
    const courseId = parseCourseId(rawCourseId);
    const valid = usr && eml && card && courseId
        && isText(usr, MAX_NAME_LENGTH)
        && isText(eml, MAX_EMAIL_LENGTH) && EMAIL_PATTERN.test(eml)
        && typeof card === 'string' && CARD_PATTERN.test(card)
        && (pwd === undefined || pwd === null || isText(pwd, MAX_PASSWORD_LENGTH));
    if (!valid) throw new ValidationError('Bad Request');
    return { name: usr, email: eml, password: pwd, courseId, card };
}

module.exports = { parseCheckoutInput };
