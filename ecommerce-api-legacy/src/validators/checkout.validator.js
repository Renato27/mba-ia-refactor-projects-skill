const { ValidationError } = require('../errors');

const isText = (value) => typeof value === 'string';

function parseCheckoutInput(body = {}) {
    const { usr, eml, pwd, c_id: courseId, card } = body;
    const valid = usr && eml && courseId && card && isText(usr) && isText(eml) && isText(card)
        && (pwd === undefined || pwd === null || isText(pwd));
    if (!valid) throw new ValidationError('Bad Request');
    return { name: usr, email: eml, password: pwd, courseId, card };
}

module.exports = { parseCheckoutInput };
