from fastapi import FastAPI, HTTPException
import httpx

app = FastAPI()

@app.get("/")
async def root():
    return {"status": "ok", "message": "MOEX proxy is running"}

@app.get("/stock/{ticker}")
async def get_stock_price(ticker: str):
    ticker = ticker.upper()
    
    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json?iss.meta=off&iss.only=marketdata&marketdata.columns=LAST,PREVPRICE"
    
    async with httpx.AsyncClient() as client:
        try:
            # ВНИМАНИЕ: Добавлено verify=False, чтобы обойти ошибку SSL-сертификата
            response = await client.get(url, timeout=10.0, verify=False)
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=f"Ошибка MOEX API: HTTP {response.status_code}")

            data = response.json()
            rows = data.get('marketdata', {}).get('data', [])
            
            if not rows or len(rows[0]) < 2:
                raise HTTPException(status_code=404, detail=f"Нет данных по тикеру {ticker}. Возможно, торги не идут.")
            
            last_price = rows[0][0]
            prev_price = rows[0][1]
            price = last_price if last_price is not None else prev_price
            
            if price is None:
                raise HTTPException(status_code=404, detail=f"Цена для {ticker} не найдена.")

            return {"ticker": ticker, "price": price}
            
        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Ошибка сети: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка: {str(e)}")
