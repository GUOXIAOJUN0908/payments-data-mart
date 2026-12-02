{% docs gmv %}
**GMV (gross merchandise value).** Value of completed payments (succeeded or later refunded), in SGD, converted
at the mid-market rate of the payment date. Refunds do not reduce GMV; they reduce revenue in the refund month.
{% enddocs %}

{% docs fee_revenue %}
**Fee revenue.** Fees charged on completed payments, in SGD (merchant discount rate for acquiring, transfer fee
for payouts). Reversed in the month of a refund.
{% enddocs %}

{% docs fx_revenue %}
**FX revenue (FX margin earned).** For payouts: GMV minus what the beneficiary received, valued at the mid-market
rate. For inbound acquiring: GMV minus the SGD the merchant received. Zero for domestic payments.
{% enddocs %}

{% docs net_revenue %}
**Net revenue.** Fee revenue plus FX revenue, recognised when a payment completes and reversed in the month it is
refunded. This is the rule Finance uses, so it ties to the ledger.
{% enddocs %}

{% docs take_rate %}
**Take rate.** Net revenue divided by GMV. A ratio: never sum or average it across rows; sum net revenue and GMV
first, then divide.
{% enddocs %}

{% docs fx_margin %}
**FX margin.** FX revenue divided by GMV.
{% enddocs %}

{% docs active_merchants %}
**Active merchants.** Distinct merchants with at least one completed payment in the month. A distinct count, so it
cannot be summed across corridors or products.
{% enddocs %}

{% docs settlement_hours %}
**Settlement turnaround (TAT).** Hours from a payment's completion to the settlement batch that paid it out.
Reported as the median and the 90th percentile.
{% enddocs %}

{% docs success_rate %}
**Success rate.** Share of attempted payments that did not fail (succeeded or later refunded).
{% enddocs %}

{% docs kyt_alert_rate %}
**KYT alert rate.** Transaction monitoring alerts per 1,000 payments.
{% enddocs %}
