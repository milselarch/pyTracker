import misc from './misc'
import { resolve } from 'dns';
const readline = require('readline');
const assert = require('./assert.js')
const yaml = require('js-yaml');
const fs = require('fs');
const uuid = require('getmac')
const sha256 = require('sha256')
const path = require('path');

const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout
});  

let MAC_HASH: string
async function GET_MAC_HASH () {
    while (MAC_HASH === undefined) {
        misc.sleepAsync(1000)
    }

    return MAC_HASH
}
uuid.getMac((err, macAddress: string) => {
    // '98-29-A6-4A-06-48'
    if (err)  throw err
    const MAC_ADDR = macAddress.replace(/-/g, '').toLowerCase()
    MAC_HASH = sha256(MAC_ADDR)
    // '9829A64A0648'
    console.log(macAddress)
})

class ConfigFileError extends Error {}

class config {
    static data: Object = {
        'text-file': null,
        'sqlite-file': null,
        'cheaklist-file': null
    }

    static filename: string = 'data/config.yml'

    constructor (open=true) {
        const self = this

        try {
            self.open()
        } catch (err) {
            if (!(err instanceof ConfigFileError)) {
                throw err
            } else {
                self.makeDefaults()
            }
        }
    }

    getItem (item) {
        return config.data[item]
    }

    setItem (key, value) {
        assert(config.data.hasOwnProperty(key))
        config.data[key] = value
    }

    async update () {
        const self = this

        try {
            self.open()
        } catch (err) {
            if (!(err instanceof ConfigFileError)) {
                throw err
            } else {
                console.log("ERR: CONFIG FILE NOT FOUND")
            }
        }

        for (const key in config.data) {
            const current = config.data[key]

            if (current === null) {
                await new Promise((resolve, reject) => {
                    rl.question(`${key}: `, (answer) => {
                        config.data[key] = answer
                        rl.close()
                        return resolve(true)
                    });
                })
            } else {
                await new Promise((resolve, reject) => {
                    rl.question(`${key} [${current}]: `, (param) => {
                        if (param === "") {
                            config.data[key] = current
                        } else {
                            config.data[key] = param
                        }
                        
                        rl.close()
                        return resolve(true)
                    });
                })
            }
        }

        self.writeOut()
    }

    open () {
        const self = this

        return new Promise((resolve, reject) => {
            fs.readFile(config.filename, 'r', (err, data) => {
                if (err) { throw err }
                // http://nodeca.github.io/js-yaml/
                data = data.replace(/\t/g, ' '.repeat(4))
                const doc = yaml.safeLoad(data)

                for (const key in data) {
                    if (config.data.hasOwnProperty(key)) {
                        config.data[key] = data[key]
                    }
                }

            });
        })
    }

    async makeDefaults () {
        for (const key in config.data) {
            const current = config.data[key]
            await rl.question(`${key} [${current}]: `, (param) => {
                config.data[key] = param
            })
        }
    }

    writeOut () {
        return new Promise((resolve, reject) => {
            fs.writeFile(config.filename, config.data, (err) => {
                if (err) throw err;
                return resolve(true)
            });
        })
    }

    getDefaultFile () {
        let filename: string = config.filename
        
        if (filename === null) {
            filename = `${__dirname}${path.sep}slot history.txt`
        }

        return filename
    }
}