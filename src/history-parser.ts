const fs = require('fs')

import assert from './assert'
import misc from './misc'
import { resolve } from 'path';

class Day {
    static records = {};
    static daySeconds: number = 24 * 60 * 60 * 1000;

    date: string
    timeSlots: Array<Object>
    reasons: Array<String>
    valid: boolean
    debt: Number
    dental: any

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

    getDateTime = () => this._getDateTime()
    _getDateTime () {
        assert(this.date === this.date.trim())
        const pattern = /([0-9]+)-([0-9]+)-([0-9]+)/
        const matches = misc.reMatch(this.date, pattern)

        assert(matches.length === 3)
        const [dd, mm, yy] = matches.map((value) => Number(value))
        const date = new Date(yy, mm - 1, dd)
        return date
    }

    getEpochDays = () => this._getEpochDays()
    _getEpochDays () {
        const date = this._getDateTime()
        assert(date instanceof Date)

        const days = Math.floor((
            date.valueOf() - 
            (new Date(1970, 0, 1)).valueOf()
        ) / Day.daySeconds)
        return days
    }
    
    encode = () => this._encode()
    _encode () {
        const self = this
        return {
            'date': self.date,
            'timeSlots': self.timeSlots,
            'reasons': self.reasons,
            'valid': self.valid,
            'debt': self.debt
        }
    }

    getSurplus = () => this._getSurplus()
    _getSurplus () {
        return this.timeSlots.reduce((total: number, slot: any) => {
            return total +  slot.surplus * slot.duration
        }, 0)
    }

    isDentalSlot = (slot) => Day._isDentalSlot(slot)
    static _isDentalSlot (slot: any): boolean {
        const flags = "([BWF])?".repeat(3)
        const pattern = new RegExp(`dental care: ${flags}(?:\s.*)?$`)
        const matches = misc.reMatch(slot.name, pattern)
        return matches.length > 0
    }

    getSocialisedTime = () => this._getSocialisedTime()
    _getSocialisedTime (): number {
        let duration: number = 0
        
        for (const slot of this.timeSlots) {
            if (this.isDentalSlot(slot)) {
                duration += slot['duration']
            }
        }

        duration += this._getSlotsHourCount('walk', 'socialised')
        return duration
    }

    getDental = (s) => this._getDental(s)
    _getDental (sessions: Object) {
        const flags = "([BWF])?".repeat(3)
        const pattern = new RegExp(`dental care: ${flags}(?:\s.*)?$`)
        
        for (const slot of this.timeSlots) {
            const matches = misc.reMatch(slot['name'], pattern)

            for (const flag of matches) {
                if (sessions.hasOwnProperty(flag)) {
                    sessions[flag] += 1
                }
            }
        }

        this.assignDental(sessions)
        sessions["B"] = Math.max(-2, sessions["B"] - 2)
        sessions["W"] = Math.max(-2, sessions["W"] - 2)
        sessions["F"] = Math.max(-1, sessions["F"] - 1)
        return sessions
    }

    assignDental = (s) => this._assignDental(s)
    _assignDental (sessions: Object) {
        this.dental = misc.clone(sessions)
    }

    isDentalValid = () => this._isDentalValid()
    _isDentalValid () {
        if (this.dental === null) {
            return false
        }
        for (const flag of this.dental) {
            if (this.dental[flag] < 0) {
                return false
            }
        }
        return true
    }

    getHours = () => this._getHours()
    _getHours () {
        return this.timeSlots.reduce((total, slot) => {
            return total + slot['duration']
        }, 0)
    }

    getSlotsHourCount = (...r) => this._getSlotsHourCount(...r)
    _getSlotsHourCount (...slotNames: string[]): number {
        let hours: number = 0
        
        for (const name of slotNames) {
            hours += this.timeSlots.reduce((total: number, slot) => {
                if (slot['name'] === name) {
                    return total + slot['duration']
                } else {
                    return total
                }
            }, 0)
        }

        return hours
    }

    _getValid () {
        let valid: any = this.valid
        const hours: number = this._getHours()
        const socialised: boolean = (
            this._getSlots(0.5).reduce(slot => slot['name'])
        ).includes('socialised') || this.isDentalValid()

        if (valid === 'F') {
            valid = (hours >= 6) && socialised
        } else if (valid === 'C') {
            valid = socialised
        }

        valid = valid && (hours >= 3)
        return valid
    }

    getSlots = (d) => this._getSlots(d)
    _getSlots (duration: undefined | number) {
        if (duration === undefined) {
            return misc.clone(this.timeSlots)
        } else {
            return this.timeSlots.filter((slot) => {
                return slot['duration'] === duration
            })
        }
    }
}

class History {
    filename: any
    days: Array<Day>
    mapping: Object

    constructor () {
        this.filename = null
        this.days = []
        this.mapping = {}
    }

    get length (): number {
        return this.days.length
    }

    getItem = (item) => this.__getitem__(item)
    __getitem__ (item: number | string) {
        if (typeof item === 'number') {
            return this.days[item]
        } else if (typeof item === 'string') {
            return this.mapping[item]
        }
    }

    index = (day) => this._index(day)
    _index (day: Day) {
        for (let k = 0; k < this.days.length; k++) {
            if (this.days[k] === day) {
                return k
            }
        }
        return -1
    }

    async _readChunks (
        filename: string = 'slot history.txt'
    ): Promise<Array<Array<string>>> 
    {
        const sep = '----------------'

        const rawData: string = await new Promise<string>((resolve, reject) => {
            fs.readFile(filename, 'utf8', (err, rawData: string) => {
                if (err) { return resolve(null) }
                return resolve(rawData)
            })
        })

        if (rawData === null) { return [] }

        const seperators = misc.reMatch(rawData, "-{5,}", true)
        seperators.map(s => assert(s === sep))
        const rawDays: Array<string> = rawData.split(sep)
        const days: Array<Array<string>> = []

        for (let k = 0; k < rawDays.length; k++) {
            // rtrim
            let dayString = rawDays[k].replace(/\s+$/g, "")
            const dayLines = dayString.split('\n')
            days[k] = dayLines.map(s => s.trim())

            if (k !== 0) {
                assert(days[k][0] === '')
                // rawData[k] = rawData[k][1:]
                days[k].splice(0, 1)
            }
        }

        return days
    }

    filterDate = (date) => this._filterDate(date)
    _filterDate (date: string) {
        return this._oldFilterDate(date)
    }

    oldFilterDate = (date) => this._oldFilterDate(date)
    _oldFilterDate (date: string) {
        let valid: any = true
        let debt = null
        
        // 'potato C adasd' => 'adasd'
        // date = date[date.index('C ')+1:].strip()

        if (date.includes('C ')) {
            date = date.slice(date.indexOf('C ') + 2).trim()
            valid = 'C'
        }
        if (date.includes('S ')) {
            date = date.slice(date.indexOf('S ') + 2).trim()
        }
        if (date.includes('F ')) {
            date = date.slice(date.indexOf('F ') + 2).trim()
            valid = 'F'
        }
        if (date.includes('X ')) {
            date = date.slice(date.indexOf('X ') + 2).trim()
            valid = false
        }
        if (date.includes('N ')) {
            date = date.slice(date.indexOf('N ') + 2).trim()
            valid = false
        }

        if (date.includes(' ')) {
            debt = date.slice(date.indexOf(' ') + 1).trim()
            if (debt[debt.length - 1] === '.') { debt}
        }

        assert(!date.includes(' '))
        assert(!date.includes(':'))
        return [date, valid, debt]
    }

    getSlots = (chunk) => this._getSlots(chunk)
    _getSlots(chunk: Array<string>) {
        let slots = chunk.slice()
        let reasons: Array<string>

        if (chunk.includes('')) {
            slots = slots.slice(0, slots.indexOf(' '))
            reasons = slots.slice(slots.indexOf(' '))
            while (reasons.includes('')) {
                reasons.splice(reasons.indexOf(''), 1)
            }
        } else {
            reasons = []
        }

        return [slots, reasons]
    }

    getDay = (a1, a2, a3, a4, a5) => this._getDay(a1, a2, a3, a4, a5)
    _getDay(rawSlots: Array<string>, date, valid, reasons, debt=null) {
        const halfs = [], slots = []
        
        let i = 0
        let slot = null
        const timePattern = /^:[0-5]?[0-9](:[0-5]?[0-9])?\s.+/

        while (i < rawSlots.length) {
            let rawSlot = rawSlots[i]

            if (rawSlot.indexOf('0.5 ') > -1) {
                rawSlot = rawSlot.slice(rawSlot.indexOf('0.5 ') + 4)
                const slot = {name: rawSlot, duration: 0.5}
                
            } else if (misc.reMatch(rawSlot, timePattern) !== []) {
                const timeStr = rawSlot.slice(1, rawSlot.indexOf(' '))
                let seconds: number = 0

                if (timeStr.includes(':')) {
                    const tuple = timeStr.split(':').map(x => Number(x))
                    assert(tuple.length === 2)
                    seconds = tuple[0] * 60 + tuple[1]
                } else {
                    seconds = Number(timeStr) * 60
                }

                rawSlot = rawSlot.slice(rawSlot.indexOf(' ') + 1)
                slot = {name: rawSlot, duration: seconds / 3600}
            } else {
                slot = {name: rawSlot, duration: 1}
            }

            if (slot.name === 'socialised') {
                slot.surplus = 1
            } else if ('+-'.indexOf(slot.name[0])) {
                slot.surplus = slot.name[0] === '+' ? 1 : -1
                slot.name = slot.name.slice(1)
            } else {
                slot.surplus = 0
            }

            slots.push(slot)
            i++
        }

        const day = new Day({
            date: date, timeSlots: slots, reasons: reasons,
            valid: valid, debt: debt
        })
        return day
    }

    assertNotEmpty = () => this._assertNotEmpty()
    _assertNotEmpty () {
        assert(this.days.length !== 0)
    }

    read = async (a, b) => await this._read(a, b)
    async _read (filename: string = null, output: boolean = false) {
        if (filename === null) {
            if (this.filename === null) {
                filename = 'slot history.txt'
            } else {
                filename = this.filename
            }
        } else {
            this.filename = filename
        }

        const data = await this._readChunks(filename)
        this.mapping = {}
        this.days = []

        let prevDate = ''
        let prevDebt = 0
        let prevValid = false
        let debt = 0

        for (let k = 0; k < data.length; k++) {
            let date = '', valid = null

            if (k !== data.length - 1) {
                const header = data[k][data[k].length - 1]
                data[k].splice(data[k].length - 1)

                let [date, valid, debt] = this.filterDate(header)
            }

            let [slots, reasons] = this.getSlots(data[k])

            if (k !== 0) {
                const day: Day = this._getDay(
                    slots,prevDate,prevValid,reasons,prevDebt
                )

                assert(!day.date.includes('-'))
                this.mapping[day.date] = day
                this.days.push(day)
           }

           prevDate = date
           prevValid = valid
           prevDebt = debt
        }

        this.days.reverse()

        prevDebt = 0
        const dentalSessions = {B: 0, F: 0, W: 0}
        for (let k = 0; k < this.days.length; k++) {
            const day = this.days[k]

            if (day.debt === null) {
                prevDate += day.getSurplus()
                day._getDental(dentalSessions)
                day.debt = prevDebt
            }
        }

        if (output === true) {
            return this.days
        }
    }
}

export default History