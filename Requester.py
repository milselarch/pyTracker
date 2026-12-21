import requests
import json
import time

"""
PING-RES {
  "msg": "Token has expired"
}
"""


class Requester(object):
    def __init__(self, creds):
        self.creds = creds

    @property
    def reqHeader(self):
        return self.creds.reqHeader

    @property
    def server(self):
        return self.creds.patchAddress(self.creds.server)

    @property
    def username(self):
        return self.creds.username

    @property
    def password(self):
        return self.creds.password

    @property
    def access_token(self):
        return self.creds.access_token

    @property
    def refresh_token(self):
        return self.creds.refresh_token

    @property
    def device(self):
        return self.creds.getDevice()

    def safePost(self, *args, timeout=5, **kwargs):
        result = requests.post(
            *args, **kwargs, headers=self.reqHeader,
            timeout=timeout
        )

        if result.status_code == 502:
            print(f'POST 502 ERROR')
            time.sleep(1)

            return self.safePost(*args, **kwargs)

        if result.status_code == 401:
            msg, jsonResult = None, result.json()
            if "msg" in jsonResult:
                msg = jsonResult["msg"]

            if msg == "Token has expired":
                self.creds.serverTokenRefresh(commit=False)
                return self.safePost(*args, **kwargs)

        return result

    def ping(self):
        endpoint = f"{self.server}/ping"
        result = self.safePost(endpoint, json={
            'username': self.username,
            'access_token': self.access_token,
            'device': self.device
        })

        return result

    def refresh(self):
        return requests.post(
            f"{self.server}/refresh", headers={
                'Authorization': f"Bearer {self.refresh_token}"
            }, timeout=4
        )

    def login(self):
        return requests.post(f"{self.server}/login", json={
            'username': self.username, 'password': self.password,
            'device': self.device
        }, timeout=5)

    def getLastUpdate(self):
        endpoint = f'{self.server}/last-update'

        result = self.safePost(endpoint, json={
            'username': self.creds.username,
            'access_token': self.creds.access_token,
            'device': self.creds.getDevice()
        })

        jsonResult = result.json()
        return jsonResult

    def pushBatch(
        self, txBatch, rawLastTx, server=None, dayStates=None
    ):
        if server is None:
            server = self.creds.getServer()

        params = {'transactions': txBatch, 'last_tx': rawLastTx}
        if dayStates is not None:
            # presence of this key tells the server that the client is
            # sending authoritative day snapshots alongside its txs
            params['days'] = dayStates
            params['day_states'] = dayStates

        url = f"{server}/push-transactions"
        result = self.safePost(url, json=params)

        jsonResult = result.json()
        return jsonResult

    def pullBatch(self, finalTx, server):
        batch_size = self.creds.BATCH_SIZE
        jsonData = {'last_tx': finalTx, 'count': batch_size}
        endpoint = f"{server}/pull-transactions"

        jsonResult = None
        result = self.safePost(endpoint, json=jsonData)
        jsonResult = result.json()
        return jsonResult

    def pushDayStates(
        self, dayStates, lastDaySyncID=None, server=None
    ):
        if server is None:
            server = self.creds.getServer()

        params = {
            'days': dayStates,
            'day_states': dayStates,
            'last_day_sync_id': lastDaySyncID
        }
        endpoint = f"{server}/push-days"
        result = self.safePost(endpoint, json=params)
        return result.json()

    def pullDayStates(
        self, lastDaySyncID=None, server=None, count=None
    ):
        if server is None:
            server = self.creds.getServer()
        if count is None:
            count = self.creds.BATCH_SIZE

        params = {
            'last_day_sync_id': lastDaySyncID,
            'last_day_tx': lastDaySyncID,
            'count': count
        }
        endpoint = f"{server}/pull-days"
        result = self.safePost(endpoint, json=params)
        return result.json()

    def pushDays(self, dayStates, lastDaySyncID=None, server=None):
        return self.pushDayStates(
            dayStates, lastDaySyncID=lastDaySyncID, server=server
        )

    def pullDays(
        self, lastDaySyncID=None, server=None, count=None
    ):
        return self.pullDayStates(
            lastDaySyncID=lastDaySyncID, server=server, count=count
        )
