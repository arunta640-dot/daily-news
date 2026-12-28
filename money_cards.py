"""Money in 1 minute: one simple money idea a day for the Learn tab.

Written for this app. Only ideas that stay true for years: no rates, tax limits, tips or predictions.
A new card shows each day, then the list starts again.
"""
CARDS = [
    ("What is a SIP?", "A SIP puts the same amount into a mutual fund every month. When prices are low, your money buys more units. When prices are high, it buys fewer.", "₹2,000 buys 20 units at ₹100. If the price falls to ₹80, the same ₹2,000 buys 25."),
    ("What is inflation?", "Inflation means prices go up over time, so the same money buys less.", "If a meal costs ₹100 today and prices rise 6% a year, it costs about ₹179 after 10 years."),
    ("What is an emergency fund?", "It is money you keep only for sudden needs, like a hospital bill or losing a job. Many people keep 3 to 6 months of expenses.", "If you spend BHD 150 a month, 3 months is BHD 450."),
    ("What is an index fund?", "An index fund buys all the companies in a list, like the Nifty 50. Nobody picks winners, so the yearly fee is usually low.", "One Nifty 50 fund gives you a small piece of 50 big companies."),
    ("What is compounding?", "Your money earns a return. Next year, that return earns too. Time does most of the work.", "₹1,00,000 at 8% a year becomes about ₹2,16,000 in 10 years and ₹4,66,000 in 20."),
    ("What does 22 carat mean?", "Pure gold is 24 carat. In 22 carat gold, 22 parts out of 24 are gold and the rest is other metal, which makes it stronger.", "10 g of 22 carat jewellery has about 9.17 g of pure gold."),
    ("What is a making charge?", "It is what the jeweller takes for the work of making an ornament. You usually don't get it back when you sell.", "If gold costs BHD 400 and making is 10%, you pay BHD 40 more."),
    ("What is Nifty 50?", "Nifty 50 is one number that follows 50 big companies on India's National Stock Exchange. If most of them go up, the number goes up.", "If Nifty goes from 25,000 to 25,250, it is up 1%."),
    ("What is a mutual fund?", "Many people put their money together, and a fund company invests it for them. Each person owns units.", "If you own 100 units and the price is ₹50, your part is worth ₹5,000."),
    ("What is an expense ratio?", "It is the yearly fee a fund takes from your money. It looks small, but you pay it every year.", "On ₹1,00,000, a 1.5% fee is about ₹1,500 a year. A 0.2% fee is about ₹200."),
    ("NRE or NRO account?", "An NRE account is for money you earn abroad and send to India. An NRO account is for money you earn in India, like rent.", "Salary from Bahrain can go to NRE. House rent from Kerala goes to NRO."),
    ("Why does the rupee rate matter?", "When one dinar gives more rupees, your family gets more for the same salary.", "BHD 100 at ₹240 is ₹24,000. At ₹248 it is ₹24,800."),
    ("Check the full cost of sending money", "An exchange house earns from its fee and also from the rate it gives you. Compare how many rupees arrive in the end.", "No fee at ₹246 gives ₹24,600 for BHD 100. A BHD 1 fee at ₹248 gives ₹24,552."),
    ("What is diversification?", "It means not keeping all your money in one place. If one part falls, the other parts may not fall as much.", "Someone with only one company's shares can lose a lot from one piece of bad news."),
    ("What is risk?", "Risk is how much your money can go up and down, and the chance of losing some of it. A higher possible return usually comes with more risk.", "If ₹10,000 falls 50%, it is ₹5,000. It then needs to rise 100% to come back."),
    ("What is a fixed deposit?", "You give the bank money for a fixed time and it pays a fixed interest. You usually lose some interest if you take it out early.", "₹50,000 at 7% for one year earns about ₹3,500 before tax."),
    ("What is a gold ETF?", "A gold ETF is a fund that follows the gold price. You buy it like a share, so there is no locker and no making charge, but there is a small yearly fee.", "You need a demat account to buy it."),
    ("What is a demat account?", "It keeps your shares and ETFs in digital form, like a bank account keeps money. You buy and sell through a broker.", "If the broker closes, your shares are still recorded in your name at the depository."),
    ("What is liquidity?", "It means how quickly you can turn something into cash without losing much.", "Money in a bank is quick. Land can take months to sell."),
    ("What is term insurance?", "You pay a small amount every year. If you die during the term, your family gets a big amount. If you live, usually nothing comes back.", "It protects a family that depends on one person's salary."),
    ("Good loan or costly loan?", "Look at the interest rate and the total you pay back, not only the monthly amount.", "A longer loan has a smaller EMI, but you pay more interest in total."),
    ("The credit card minimum payment", "If you pay only the minimum, the rest of the bill gets high interest. Paying the full bill on time usually costs nothing extra.", "At 3% a month, BHD 100 left unpaid grows to about BHD 143 in a year."),
    ("Pay yourself first", "Move your savings on the day the salary comes. If you wait till the end of the month, there is often nothing left.", "Set an automatic transfer for the day after salary."),
    ("The rule of 72", "Divide 72 by the yearly return. The answer is about how many years your money takes to double.", "At 8% a year, 72 ÷ 8 is 9 years."),
    ("Guaranteed high return?", "If someone promises a high return with no risk, be careful. Real investments can't promise that.", "Before you pay, check if the company is registered with SEBI, or with the Central Bank of Bahrain."),
    ("Never share your OTP", "A bank will not call and ask for your OTP, PIN or CVV. If someone asks, cut the call and ring the number on your card.", "You need a PIN to send money by UPI. You never need it to receive money."),
    ("What is a nominee?", "A nominee is the person who can receive your money from the bank or fund if something happens to you.", "Check that your bank account, funds and insurance all have one."),
    ("What is asset allocation?", "It is how you divide your money between shares, deposits, gold and cash. The right mix depends on when you need the money.", "Money for a wedding next year should not depend on the share market."),
    ("What is a dividend?", "Some companies share part of their profit with the people who own their shares. That payment is a dividend. It is not promised.", "If you own 50 shares and the dividend is ₹10 a share, you get ₹500 before tax."),
    ("Why does gold move?", "Gold often goes up when people are worried or when the dollar gets weaker. It can also fall for months, so nobody can be sure.", "In India the rupee matters too. If the rupee falls, gold costs more there even when the world rate stays the same."),
    ("Need or want?", "Before you buy something big, wait two days. If you still need it, buy it.", "A phone at BHD 5 a month for 24 months costs BHD 120, not BHD 5."),
]


def for_day(date):
    title, text, example = CARDS[date.toordinal() % len(CARDS)]
    return {"title": title, "text": text, "example": example}
