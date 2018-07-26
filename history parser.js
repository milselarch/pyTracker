class Day {
    static records = {}

    constructor ({
        date = null,
        timeSlots = null,
        reasons = null,
        valid = null,
        debt = 0
    }) {
        this.date = date
        this.timeSlots = timeSlots
        this.reasons = reasons
        this.valid = valid

        this.debt = debt
        this.dental = null
    }

    getDateTime () {
        const pattern = /([0-9]+)-([0-9]+)-([0-9]+)/

        let matches = []
        let match
        while (match = pattern.exec(this.date)) {
            matches.push(match[index])
        }
        
        const {dd, mm, yy} = matches.map(
            (value) => int(value) 
        )

        // month starts at 0
        const date = new Date(yy, mm - 1, dd)
        return days
    }
}