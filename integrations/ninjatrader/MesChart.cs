// Optional local indicator. No broker requests, account access or order functions.
using System;
using System.Globalization;
using System.IO;
using System.Text;
using NinjaTrader.Data;

namespace NinjaTrader.NinjaScript.Indicators
{
    public class MesChart : Indicator
    {
        private readonly StringBuilder rows = new StringBuilder();
        private string target;
        private DateTime lastClose;

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Name = "MesChart";
                Description = "Share closed MES 5-minute bars with the local Trader website.";
                Calculate = Calculate.OnBarClose;
                IsOverlay = true;
                IsSuspendedWhileInactive = false;
            }
            else if (State == State.DataLoaded)
            {
                target = null;
                lastClose = DateTime.MinValue;
                rows.Clear();
                if (Instrument.MasterInstrument.Name != "MES" ||
                    Instrument.Expiry == DateTime.MinValue ||
                    BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 5 ||
                    BarsPeriod.MarketDataType != MarketDataType.Last || Calculate != Calculate.OnBarClose)
                {
                    Print("MesChart requires a dated MES contract, Last, 5 Minute, On bar close.");
                    return;
                }
                string expiry = Instrument.Expiry.ToString("MM-yy", CultureInfo.InvariantCulture);
                target = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                                      ".trader-v1", "MES-" + expiry + ".csv");
                rows.AppendLine("timestamp,open,high,low,close");
            }
            else if (State == State.Transition && target != null && lastClose != DateTime.MinValue)
                Publish();
        }

        protected override void OnBarUpdate()
        {
            if (target == null || BarsInProgress != 0)
                return;

            // NinjaTrader labels the close in its configured chart timezone.
            DateTime local = DateTime.SpecifyKind(Time[0], DateTimeKind.Unspecified);
            TimeZoneInfo zone = NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo;
            if (zone.IsAmbiguousTime(local) || zone.IsInvalidTime(local))
                return;
            DateTime close = TimeZoneInfo.ConvertTimeToUtc(local, zone);
            if (close <= lastClose || close > DateTime.UtcNow || close.Minute % 5 != 0)
                return;
            rows.AppendFormat(CultureInfo.InvariantCulture, "{0:o},{1},{2},{3},{4}\n",
                              close.AddMinutes(-5), Open[0], High[0], Low[0], Close[0]);
            lastClose = close;
            if (State == State.Realtime)
                Publish();
        }

        private void Publish()
        {
            string temporary = target + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                File.WriteAllText(temporary, rows.ToString(), new UTF8Encoding(false));
                if (File.Exists(target))
                    File.Replace(temporary, target, null);
                else
                    File.Move(temporary, target);
            }
            catch (IOException e) { Print("MesChart write failed: " + e.Message); }
            catch (UnauthorizedAccessException e) { Print("MesChart access denied: " + e.Message); }
            finally { if (File.Exists(temporary)) File.Delete(temporary); }
        }
    }
}
