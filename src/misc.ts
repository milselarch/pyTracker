import clone from 'clone'
import { resolve } from 'path';

class Misc {
    static reMatch (
        str: string, regex: string | RegExp,
        includeOriginal: boolean = false
    ) : Array<string> {
        if (typeof regex === 'string') {
            regex = new RegExp(regex)
        }
        
        const matches = str.match(regex)
        if (matches === null) { return [] }
        if (includeOriginal) {
            if ((matches.length > 0) && (matches[0] === str)) {
                matches.splice(0, 1)
            }
        }

        return matches
    }

    static clone (item) {
        return clone(item, undefined, undefined, undefined, undefined)
    }

    static sleepAsync (ms: Number = 1000) {
        return new Promise((resolve, reject) => {
            setTimeout(() => { resolve(true) }, ms)
        })
    }
}

export default Misc