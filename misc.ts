import clone from 'clone'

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
}

export default Misc