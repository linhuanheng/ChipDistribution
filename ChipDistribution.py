import pandas as pd
import copy
from decimal import Decimal, getcontext


class ChipDistribution():
    """
    筹码分布计算类
    用于计算股票筹码分布、获利盘比例、成本分布等指标
    """

    def __init__(self):
        """初始化筹码分布数据"""
        self.Chip = {}  # 当前获利盘，键为价格，值为筹码数量
        self.ChipList = {}  # 所有日期的筹码分布，键为日期，值为当日的筹码分布字典

    def load_data(self,data:pd.DataFrame):
        """
        加载数据
        
        :param self: 说明
        :param data: 说明
        :type data: pd.DataFrame
        """
        self.data = data

    def triangle_pdf(self, high, low, avg, prices=[float,float]):
        
        # # 设置精度为28位
        # getcontext().prec = 28
        # # 格式化为高精度类型
        # high = Decimal(f"{high}")
        # low = Decimal(f"{low}")
        # avg = Decimal(f"{avg}")
        # prices[0] = Decimal(f"{prices[0]}")
        # prices[1] = Decimal(f"{prices[1]}")

        # 左侧
        if prices[1] <= avg:
            if prices[0] == low:
                probability = ((prices[1] - low) ** 2) / ((high - low) * (avg - low))
            else:
                probability1 = ((prices[0] - low) ** 2) / ((high - low) * (avg - low))
                probability2 = ((prices[1] - low) ** 2) / ((high - low) * (avg - low))
                probability = probability2 - probability1
        # 跨区
        elif prices[0] < avg and prices[1] > avg:
            # 左侧
            probability1_1 = ((prices[0] - low) ** 2) / ((high - low) * (avg - low))
            probability1_2 = ((avg - low) ** 2) / ((high - low) * (avg - low))
            probability1 = probability1_2 - probability1_1
            # 右侧
            probability2_1 = 1 - ((high - avg) ** 2) / ((high - low) * (high - avg))
            probability2_2 = 1 - ((high - prices[1]) ** 2) / ((high - low) * (high - avg))
            probability2 = probability2_2 - probability2_1
            probability = probability2 + probability1
        # 右侧
        else:
            probability1 = 1 - ((high - prices[0]) ** 2) / ((high - low) * (high - avg))
            probability2 = 1 - ((high - prices[1]) ** 2) / ((high - low) * (high - avg))
            probability = probability2 - probability1
        return probability

    def calcuJUN(self, dateT, highT, lowT, volT, TurnoverRateT, A, minD):
        """
        均匀分布法计算筹码分布
        假设筹码在当日最高价和最低价之间均匀分布
        
        参数:
            dateT: 当前日期
            highT: 当日最高价
            lowT: 当日最低价
            volT: 当日成交量
            TurnoverRateT: 当日换手率
            A: 衰减系数
            minD: 价格最小变动单位
        """
        x = []
        # 生成从最低价到最高价的价格序列，步长为minD
        l = (highT - lowT) / minD
        for i in range(int(l)):
            x.append(round(lowT + i * minD, 2))
        
        length = len(x)
        eachV = volT / length  # 每个价格区间的均匀分布成交量
        
        # 衰减原有筹码：按照换手率衰减系数衰减前一日筹码
        for i in self.Chip:
            self.Chip[i] = self.Chip[i] * (1 - TurnoverRateT * A)
        
        # 添加当日筹码：将当日成交量按均匀分布添加到各价格区间
        for i in x:
            if i in self.Chip:
                self.Chip[i] += eachV * (TurnoverRateT * A)
            else:
                self.Chip[i] = eachV * (TurnoverRateT * A)
        
        # 保存当前日期的筹码分布
        self.ChipList[dateT] = copy.deepcopy(self.Chip)

    def calcuSin(self, dateT, highT, lowT, avgT, volT, TurnoverRateT, minD, A, last_dateT):
        """
        三角形分布法计算筹码分布
        假设筹码在平均价两侧呈三角形分布
        
        参数:
            dateT: 当前日期
            highT: 当日最高价
            lowT: 当日最低价
            avgT: 当日平均价
            volT: 当日成交量
            TurnoverRateT: 当日换手率
            minD: 价格最小变动单位
            A: 衰减系数
        """
        x = []
        # 生成从最低价到最高价的价格序列，步长为minD
        l = (highT - lowT) / minD
        for i in range(round(l)):
            x.append(round(lowT + i * minD, 2))
        
        # 计算仅今日的筹码分布（三角形分布）
        tmpChip = {}
        if len(self.ChipList)==0:
            volT = volT / TurnoverRateT
        # 为每个价格区间计算三角形分布下的筹码数量
        for i in x:
            x1 = i
            x2 = i + minD
            # 通过pdf计算对应价格区间的筹码数量
            probabitity = self.triangle_pdf(highT, lowT, avgT, [x1,x2])
            
            tmpChip[i] = probabitity * volT
        
        # 更新当前筹码
        if len(self.ChipList)==0:
            self.ChipList[dateT] = tmpChip
        else:
            # 上一日分布衰减
            last_Chip = self.ChipList[last_dateT]
            for k, v in last_Chip.items():
                # last_Chip[k] = v * (1 - TurnoverRateT * A)
                if v * (1 - TurnoverRateT * A) >= 1:
                    last_Chip[k] = v * (1 - TurnoverRateT * A) 
                else:
                    last_Chip[k] = 0
            
            # 重新合并筹码峰
            newChip = {}
            last_prices = list(last_Chip.keys())
            new_prices = list(tmpChip.keys())
            all_prices = set(last_prices + new_prices)
            prices = sorted(list(all_prices))
            for price in prices:
                # 该价位昨日和今天都存在筹码
                if price in last_Chip and price in tmpChip:
                    newChip[price] = last_Chip[price] + tmpChip[price]
                # 该价位只有昨日存在筹码
                elif price in last_Chip:
                    if last_Chip[price] >= 0:
                        newChip[price] = last_Chip[price]
                # 该价位为今日新增筹码
                elif price in tmpChip:
                    newChip[price] = tmpChip[price]
            self.ChipList[dateT] = newChip

    def calcu(self, dateT, highT, lowT, avgT, volT, TurnoverRateT, minD=0.01, flag=1, AC=1, lastdate=None):
        """
        计算指定日期的筹码分布（选择均匀分布或三角形分布）
        
        参数:
            dateT: 当前日期
            highT: 当日最高价
            lowT: 当日最低价
            avgT: 当日平均价
            volT: 当日成交量
            TurnoverRateT: 当日换手率
            minD: 价格最小变动单位，默认0.01
            flag: 计算方式标志，1为三角形分布，2为均匀分布
            AC: 衰减系数，默认1
        """
        if flag == 1:
            self.calcuSin(dateT, highT, lowT, avgT, volT, TurnoverRateT, A=AC, minD=minD, last_dateT=lastdate)
        elif flag == 2:
            self.calcuJUN(dateT, highT, lowT, volT, TurnoverRateT, A=AC, minD=minD)

    def calcuChip(self, flag=1, AC=1):
        """
        计算所有日期的筹码分布
        
        参数:
            flag: 计算方式标志，1为三角形分布，2为均匀分布
            AC: 衰减系数
        """
        low = self.data['low']
        high = self.data['high']
        vol = self.data['vol']
        TurnoverRate = self.data['turnover_rate'] / 100
        avg = self.data['aver_price']
        date = self.data['trade_date']

        for i in range(len(date)):

            if i == 0:
                lastdate = date[i]
            else:
                lastdate = date[i-1]

            highT = high[i]
            lowT = low[i]
            volT = vol[i]
            TurnoverRateT = TurnoverRate[i]
            avgT = avg[i]
            dateT = date[i]
            
            self.calcu(dateT, highT, lowT, avgT, volT, TurnoverRateT, flag=flag, AC=AC, lastdate=lastdate)

    def cost(self, N):
        """
        计算成本分布
        
        参数:
            N: 百分比（例如90表示90%的成本分布）
        
        返回:
            每个时间点的成本分布价格及集中度
        """

        N = N / 100  # 转换成百分比
        ans = []
        # 筹码价格区间
        up_price = []
        # 日期
        date_list = []

        for date_key in self.ChipList:  # ChipList本身按日期顺序存储
            Chip = self.ChipList[date_key]
            ChipKey = sorted(Chip.keys())  # 按价格排序
            total = 0  # 累计比例
            sumOf = 0  # 所有筹码的总和
            date_list.append(date_key)

            # 计算总筹码量
            for price in Chip:
                sumOf += Chip[price]

            # 按价格从低到高累加，直到超过目标百分比
            for price in ChipKey:
                tmp = Chip[price]
                tmp = tmp / sumOf  # 当前价格筹码占比
                total += tmp
                if total > N:
                    ans.append(price)
                    up_price.append(price)
                    break
        
        # 保存并转换为DataFrame格式
        res = {
            "trade_date": date_list,
            "up_price": up_price
        }
        res = pd.DataFrame(res)
        res = res.sort_values(by=["trade_date"],ascending=False,ignore_index=True)
        return res

    def calcuChip_increment(self, new_kline:pd.DataFrame, flag=1, AC=1):
        """
        增量计算筹码分布
        
        :param new_kline: 增量日K
        :type new_kline: pd.DataFrame
        :param flag: 三角形分布
        :param AC: 衰减系数
        """
        lastdate = None
        if lastdate is None:
            lastdate = max(list(self.ChipList.keys()))
        for item in new_kline.iterrows():

            highT = item[1]['high']
            lowT = item[1]['low']
            volT = item[1]['vol']
            TurnoverRateT = item[1]['turnover_rate']
            avgT = item[1]['aver_price']
            dateT = pd.to_datetime(item[1]['trade_date'])
            lastdate = new_kline['trade_date'][item[1]-0]
            self.calcu(dateT, highT, lowT, avgT, volT, TurnoverRateT, flag=flag, AC=AC, lastdate=lastdate)
