from fastapi import FastAPI, HTTPException
import httpx

app = FastAPI()

@app.get("/")
async def root():
    return {"status": "ok", "message": "MOEX proxy is running"}

@app.get("/stock/{ticker}")
async def get_stock_price(ticker: str):
    ticker = ticker.upper()
    
    # Запрашиваем дополнительные поля для резерва (MARKETPRICE, WAPRICE)
    url = (
        f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/"
        f"securities/{ticker}.json?iss.meta=off&iss.only=marketdata"
        f"&marketdata.columns=LAST,MARKETPRICE,WAPRICE,PREVPRICE"
    )
    
    async with httpx.AsyncClient(verify=False) as client:
        try:
            response = await client.get(url, timeout=10.0)
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code, 
                    detail=f"Ошибка MOEX API: HTTP {response.status_code}"
                )

            data = response.json()
            rows = data.get('marketdata', {}).get('data', [])
            
            if not rows or len(rows[0]) < 4:
                raise HTTPException(
                    status_code=404, 
                    detail=f"Инструмент {ticker} не найден или нет данных."
                )
            
            # Извлекаем все доступные цены
            last_price = rows[0][0]
            market_price = rows[0][1]
            wap_price = rows[0][2]
            prev_price = rows[0][3]
            
            # Ищем первое непустое значение
            price = last_price or market_price or wap_price or prev_price
            
            if price is None:
                raise HTTPException(
                    status_code=404, 
                    detail=f"Все котировки для {ticker} пусты. Торги закрыты."
                )

            return {"ticker": ticker, "price": price}
            
        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Ошибка сети: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка: {str(e)}")
