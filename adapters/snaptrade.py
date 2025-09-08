
import os
SNAPTRADE_CONSUMER_KEY = os.environ.get("SNAPTRADE_API_KEY")
SNAPTRADE_CLIENT_ID = "MASON-QIAN-INC-TEST-LTPBE"

from snaptrade_client import SnapTrade

class SnapTradeWrapper:
    def __init__(self, user_id: str, user_secret: str):
        self.client = SnapTrade(
            consumer_key=SNAPTRADE_CONSUMER_KEY,
            client_id=SNAPTRADE_CLIENT_ID,
        )
        self.user_id = user_id
        self.user_secret = user_secret

    def get_accounts(self) -> list[dict]:
        accounts = self.client.account_information.list_user_accounts(
            user_id=self.user_id,
            user_secret=self.user_secret
        ).body
        return accounts

    def get_account_positions(self, account_id):
        account_positions = self.client.account_information.get_user_account_positions(
            account_id=account_id,
            user_id=self.user_id,
            user_secret=self.user_secret
        ).body
        return account_positions
        

def get_snaptrade_client(user_id: str, user_secret: str):
    return SnapTradeWrapper(user_id, user_secret)