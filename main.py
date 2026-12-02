from fastapi import FastAPI, HTTPException
import httpx
import traceback

app = FastAPI()

@app.get("/")
async def root():
    return {"status": "ok", "message": "MOEX proxy is running"}

@app.get("/stock/{ticker}")
async def get_stock_price(ticker: str):
    try:
        ticker = ticker.upper()
        
        async with httpx.AsyncClient(verify=False, timeout=15.0) as client:
            # Попытка 1: Запрашиваем marketdata
            try:
                url_market = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json?iss.meta=off&iss.only=marketdata&marketdata.columns=LAST,MARKETPRICE,WAPRICE,PREVPRICE"
                res = await client.get(url_market)
                if res.status_code == 200:
                    data = res.json()
                    rows = data.get('marketdata', {}).get('data', [])
                    if rows and len(rows[0]) >= 4:
                        price = rows[0][0] or rows[0][1] or rows[0][2] or rows[0][3]
                        if price is not None:
                            return {"ticker": ticker, "price": price}
            except Exception as e:
                print(f"Ошибка в marketdata: {e}")
                pass # Идем к следующему блоку

            # Попытка 2: Запрашиваем securities (резерв)
            try:
                url_sec = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json?iss.meta=off&iss.only=securities&securities.columns=PREVPRICE"
                res = await client.get(url_sec)
                if res.status_code == 200:
                    data = res.json()
                    rows = data.get('securities', {}).get('data', [])
                    if rows and len(rows[0]) >= 1:
                        price = rows[0][0]
                        if price is not None:
                            return {"ticker": ticker, "price": price}
            except Exception as e:
                print(f"Ошибка в securities: {e}")
                pass

            # Если обе попытки не увенчались успехом
            raise HTTPException(status_code=404, detail=f"Нет данных по {ticker}")
            
    except HTTPException:
        raise # Пропускаем наши 404 ошибки дальше
    except Exception as e:
        # Если произошла любая другая ошибка, выводим её в логи Render и возвращаем текст в Google
        print("Критическая ошибка:")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Критическая ошибка сервера: {str(e)}")
