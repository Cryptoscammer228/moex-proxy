from fastapi import FastAPI, HTTPException
import requests
import urllib3

# Отключаем предупреждения об отключенном SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = FastAPI()

@app.get("/")
async def root():
    return {"status": "ok", "message": "MOEX proxy is running"}

@app.get("/stock/{ticker}")
async def get_stock_price(ticker: str):
    try:
        ticker = ticker.upper()
        
        # Попытка 1: Запрашиваем marketdata
        url_market = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json?iss.meta=off&iss.only=marketdata&marketdata.columns=LAST,MARKETPRICE,WAPRICE,PREVPRICE"
        
        try:
            res = requests.get(url_market, verify=False, timeout=15)
            if res.status_code == 200:
                data = res.json()
                rows = data.get('marketdata', {}).get('data', [])
                if rows and len(rows[0]) >= 4:
                    price = rows[0][0] or rows[0][1] or rows[0][2] or rows[0][3]
                    if price is not None:
                        return {"ticker": ticker, "price": price}
        except Exception as e:
            print(f"Ошибка marketdata: {e}")

        # Попытка 2: Резервный запрос
        url_sec = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json?iss.meta=off&iss.only=securities&securities.columns=PREVPRICE"
        try:
            res = requests.get(url_sec, verify=False, timeout=15)
            if res.status_code == 200:
                data = res.json()
                rows = data.get('securities', {}).get('data', [])
                if rows and len(rows[0]) >= 1:
                    price = rows[0][0]
                    if price is not None:
                        return {"ticker": ticker, "price": price}
        except Exception as e:
            print(f"Ошибка securities: {e}")

        raise HTTPException(status_code=404, detail=f"Нет данных по {ticker}")
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")
