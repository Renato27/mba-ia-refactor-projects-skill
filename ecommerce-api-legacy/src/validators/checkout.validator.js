const { ValidationError } = require('../errors');
const { ERROR_MESSAGES } = require('../constants');
const { parseSafeInt } = require('./integer');

const MAX_NAME_LENGTH = 255;
const MAX_EMAIL_LENGTH = 254;
const MAX_PASSWORD_LENGTH = 1024;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+$/;
const MIN_CARD_DIGITS = 4;
const MAX_CARD_DIGITS = 19;
const CARD_PATTERN = new RegExp(`^\\d{${MIN_CARD_DIGITS},${MAX_CARD_DIGITS}}$`);

const isText = (value, maxLength) => typeof value === 'string' && value.length <= maxLength;

// c_id aceita inteiro positivo, como número ou como texto numérico.
const parseCourseId = (value) => parseSafeInt(value) || null;

function parseCheckoutInput(body = {}) {
    const { usr, eml, pwd, c_id: rawCourseId, card } = body;
    const courseId = parseCourseId(rawCourseId);
    const valid = usr && eml && card && courseId
        && isText(usr, MAX_NAME_LENGTH)
        && isText(eml, MAX_EMAIL_LENGTH) && EMAIL_PATTERN.test(eml)
        && typeof card === 'string' && CARD_PATTERN.test(card)
        && (pwd === undefined || pwd === null || isText(pwd, MAX_PASSWORD_LENGTH));
    if (!valid) throw new ValidationError(ERROR_MESSAGES.BAD_REQUEST);
    return { name: usr, email: eml, password: pwd, courseId, card };
}

module.exports = { parseCheckoutInput };
