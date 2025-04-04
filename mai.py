# File: mai_revised_v3.py (Faster Waits)

import time
import random
import logging
import os
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
    WebDriverException,
    ElementNotInteractableException
)

# --- Logging setup (identical) ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)

class InstagramBot:
    # --- __init__, load_mentions, check_for_rate_limiting, refresh_page (identical) ---
    def __init__(self):
        """
        Initialize the Instagram bot to work with an already open Instagram session
        """
        print("Initializing Instagram Bot...")
        logging.info("Starting bot initialization")
        self.driver = None
        self.wait_time = 20 # General wait time for elements

        while self.driver is None: # Loop until connection is successful or user quits
            try:
                # Setup Chrome driver
                print("Setting up Chrome options...")
                options = webdriver.ChromeOptions()
                options.add_argument("--disable-notifications")
                options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

                # Connect to Chrome
                print("Connecting to Chrome browser (Port 9222)...")
                self.driver = webdriver.Chrome(options=options)

                print(f"Successfully connected to Chrome!")
                # Log the current URL to confirm we're on the right page
                current_url = self.driver.current_url
                print(f"Current page: {current_url}")
                logging.info(f"Successfully connected. Current URL: {current_url}")

                # Verify we're on Instagram
                if "instagram.com" not in current_url:
                    print("⚠️ WARNING: You don't appear to be on Instagram.")
                    print("   Please navigate to the specific Instagram post you want to comment on.")
                    input("   Press Enter AFTER navigating to the correct Instagram post...")
                    current_url = self.driver.current_url
                    print(f"Current page is now: {current_url}")
                    if "instagram.com/p/" not in current_url and "instagram.com/reel/" not in current_url:
                         print("❌ ERROR: Still not on an Instagram post page. Exiting.")
                         sys.exit(1)

            except WebDriverException as e:
                print(f"❌ ERROR connecting to Chrome: {str(e)}")
                print("\n==== TROUBLESHOOTING TIPS ====")
                print("1. Ensure Chrome is running and was started with the debugging port.")
                print('   Example command: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222')
                print("   (Adjust the path to your Chrome installation if necessary)")
                print("2. Make sure NO OTHER Chrome window was opened using this debugging port.")
                print("3. Close ALL Chrome windows/processes and try starting Chrome with the command again.")
                print("4. Ensure no other script/program is connected to port 9222.")
                print("============================\n")

                retry = input("Connection failed. Try again? (y/n): ").lower()
                if retry != 'y':
                    print("Exiting...")
                    sys.exit(1)
                print("Retrying connection...")
                time.sleep(2) # Short pause before retry

            except Exception as e:
                print(f"❌ An unexpected error occurred during initialization: {str(e)}")
                logging.exception("Unexpected initialization error")
                sys.exit(1)

    def load_mentions(self, filename):
        """
        Load mentions from a file
        """
        mentions = []
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                mentions = [line.strip() for line in f if line.strip() and not line.strip().startswith('//')]
            if mentions:
                print(f"Loaded {len(mentions)} mentions from {filename}")
                logging.info(f"Loaded {len(mentions)} mentions from {filename}")
            else:
                print(f"⚠️ WARNING: No valid mentions found in {filename}.")
                logging.warning(f"No valid mentions found in {filename}.")
            return mentions
        except FileNotFoundError:
             print(f"❌ ERROR: Mentions file not found: {filename}")
             logging.error(f"Mentions file not found: {filename}")
             return []
        except Exception as e:
            print(f"❌ ERROR: Failed to load mentions from {filename}: {str(e)}")
            logging.exception(f"Failed to load mentions from {filename}")
            return []

    def check_for_rate_limiting(self):
        """
        Check if Instagram shows signs of rate limiting or action blocks.
        Returns True if rate limited, False otherwise.
        """
        rate_limit_indicators = [
            "//div[contains(text(), 'Try again later')]",
            "//div[contains(text(), 'Action Blocked')]",
            "//div[contains(text(), 'temporarily blocked')]",
            "//div[contains(text(), 'Tell us if you think we made a mistake')]",
            "//span[contains(text(), 'Try again later')]",
            "//h2[contains(text(), 'Try Again Later')]", # Check headings too
        ]

        page_source = self.driver.page_source.lower() # Check source for keywords too
        if "action blocked" in page_source or "try again later" in page_source:
             print("⚠️ RATE LIMITING DETECTED (via page source)! Instagram may have temporarily blocked commenting.")
             logging.warning("Rate limiting detected via page source check.")
             return True

        for indicator in rate_limit_indicators:
            try:
                # Use a short wait time for these checks
                element = WebDriverWait(self.driver, 1).until( # Slightly faster check
                    EC.presence_of_element_located((By.XPATH, indicator))
                )
                if element.is_displayed():
                    print(f"⚠️ RATE LIMITING DETECTED (Indicator: {indicator})! Instagram has temporarily blocked commenting.")
                    logging.warning(f"Rate limiting detected via XPath: {indicator}")
                    return True
            except (NoSuchElementException, TimeoutException):
                pass # Indicator not found, which is good
            except Exception as e:
                # Log other potential errors during check, but don't stop the bot
                logging.warning(f"Minor error during rate limit check for indicator {indicator}: {e}")
                pass

        return False

    def refresh_page(self):
        """
        Refresh the current page and wait for it to load.
        Returns True if successful, False otherwise.
        """
        try:
            current_url = self.driver.current_url
            print(f"Attempting to refresh page: {current_url}")
            logging.info(f"Refreshing page: {current_url}")
            self.driver.refresh()

            # Wait for page load indicator (e.g., comment box reappearance or readyState)
            WebDriverWait(self.driver, self.wait_time).until(
                lambda driver: driver.execute_script("return document.readyState") == "complete"
            )
            # Add an extra explicit wait for safety after refresh
            time.sleep(random.uniform(3, 5)) # Slightly shorter refresh wait
            print("Page refreshed successfully.")
            logging.info("Page refreshed successfully.")
            return True
        except Exception as e:
            print(f"❌ ERROR: Failed to refresh page: {str(e)}")
            logging.exception("Failed to refresh page.")
            return False

    def find_and_click_comment_box(self, max_retries=3):
        """
        Find and click on the comment box using various possible selectors.
        Retries with refresh if necessary. Returns the *selector* if successful, None otherwise.
        """
        comment_selectors = [
            "//textarea[@aria-label='Add a comment…']",
            "//*[@data-testid='post-comment-text-area']",
            "//div[@role='button' and contains(., 'Add a comment')]",
            "//span[text()='Add a comment…']",
            "//form//textarea",
            "//div[contains(@class,'x1i10hfl')]//textarea",
            "//textarea[contains(@placeholder, 'comment')]",
            "//textarea[@placeholder='Add a comment…']",
        ]
        successful_selector = None

        for attempt in range(max_retries):
            # Reduced print frequency for finding attempts unless debugging
            # print(f"Finding comment box (Attempt {attempt + 1}/{max_retries})...")
            if self.check_for_rate_limiting():
                print("Rate limiting detected. Aborting comment attempt.")
                return None

            for selector in comment_selectors:
                try:
                    # Reduced wait slightly for presence check
                    comment_input = WebDriverWait(self.driver, 8).until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                    # Keep scroll and brief pause
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment_input)
                    time.sleep(random.uniform(0.4, 0.8))

                    # Reduced wait slightly for clickable check
                    comment_input = WebDriverWait(self.driver, 4).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )

                    try:
                        actions = ActionChains(self.driver)
                        actions.move_to_element(comment_input).click().perform()
                        print(f"✅ Found and clicked comment box using selector: {selector}")
                        logging.info(f"Clicked comment box using selector: {selector}")
                        successful_selector = selector
                        time.sleep(random.uniform(1.0, 1.8)) # Slightly shorter post-click pause
                        return successful_selector
                    except (ElementClickInterceptedException, ElementNotInteractableException) as e:
                        # print(f"   Click failed for {selector}. Trying JS click...") # Reduce noise
                        logging.warning(f"Direct click failed for {selector}: {e}. Trying JS.")
                        try:
                            self.driver.execute_script("arguments[0].click();", comment_input)
                            print(f"✅ Found and clicked comment box using JS selector: {selector}")
                            logging.info(f"Clicked comment box using JS selector: {selector}")
                            successful_selector = selector
                            time.sleep(random.uniform(1.0, 1.8)) # Slightly shorter post-click pause
                            return successful_selector
                        except Exception as js_e:
                            # print(f"   JS click also failed for {selector}: {js_e}") # Reduce noise
                            logging.warning(f"JS click failed for {selector}: {js_e}")
                            continue
                    except StaleElementReferenceException:
                         print(f"   Stale element reference during click for {selector}.")
                         logging.warning(f"Stale element reference during click for {selector}.")
                         break
                    except Exception as click_e:
                         print(f"   Unexpected error clicking {selector}: {click_e}")
                         logging.warning(f"Unexpected error clicking {selector}: {click_e}")
                         continue

                except (TimeoutException, NoSuchElementException):
                    pass
                except StaleElementReferenceException:
                    # print(f"   Stale element reference while finding/waiting for {selector}.") # Reduce noise
                    logging.warning(f"Stale element reference while finding {selector}.")
                    break
                except Exception as find_e:
                     # print(f"   Error finding/interacting with selector {selector}: {find_e}") # Reduce noise
                     logging.warning(f"Error with selector {selector}: {find_e}")

            if attempt < max_retries - 1:
                print(f"Comment box not found/clickable in attempt {attempt + 1}. Refreshing page and retrying...")
                if not self.refresh_page():
                    print("Page refresh failed. Cannot continue finding comment box.")
                    return None
                time.sleep(random.uniform(2, 4)) # Shorter post-refresh wait
            else:
                 print(f"❌ ERROR: Could not find or click the comment box after {max_retries} attempts.")
                 logging.error("Failed to find and click comment box after multiple retries and refreshes.")
                 return None
        return None


    def comment_with_mentions(self, mentions_batch):
        """
        Post a comment with the given batch of mentions. Handles stale elements during typing.
        Returns:
            'success' if comment posted successfully.
            'rate_limited' if rate limiting was detected.
            'failed' if any other error occurred.
        """
        try:
            successful_selector = self.find_and_click_comment_box()

            if successful_selector is None:
                if self.check_for_rate_limiting():
                    return 'rate_limited'
                print("Failed to find/click comment input element.")
                return 'failed'

            comment = ' '.join(mentions_batch)
            # print(f"   Typing comment: {comment}") # Reduce noise

            typing_attempts = 0
            max_typing_attempts = 2
            text_entered = False

            while typing_attempts < max_typing_attempts and not text_entered:
                typing_attempts += 1
                try:
                    # print(f"   Re-validating comment input element (Attempt {typing_attempts})...") # Reduce noise
                    # Reduced wait for re-validation
                    comment_input = WebDriverWait(self.driver, 7).until(
                        EC.element_to_be_clickable((By.XPATH, successful_selector))
                    )
                    # print("   Element re-validated.") # Reduce noise

                    try:
                        comment_input.clear()
                        time.sleep(random.uniform(0.2, 0.4)) # Slightly faster clear wait
                    except Exception as clear_err:
                        # print(f"      Minor error clearing input (Attempt {typing_attempts}): {clear_err}") # Reduce noise
                        logging.warning(f"Minor error clearing input: {clear_err}")

                    # Keep inter-character delay, it's important for mentions
                    for char in comment:
                        comment_input.send_keys(char)
                        time.sleep(random.uniform(0.05, 0.15))

                    text_entered = True
                    # print(f"   Entered comment text (Attempt {typing_attempts}).") # Reduce noise
                    logging.info(f"Entered comment text successfully on attempt {typing_attempts}.")

                except StaleElementReferenceException:
                    print(f"   Stale element encountered during typing (Attempt {typing_attempts}). Retrying...")
                    logging.warning(f"StaleElementReferenceException during typing attempt {typing_attempts}")
                    if typing_attempts >= max_typing_attempts:
                        print("      Max typing retries reached after stale element. Failing batch.")
                        return 'failed'
                    time.sleep(random.uniform(0.8, 1.5)) # Wait before retrying typing
                except (TimeoutException, NoSuchElementException):
                     print(f"   Could not re-find comment input using selector {successful_selector} before typing (Attempt {typing_attempts}). Failing.")
                     logging.error(f"Failed to re-find comment input before typing attempt {typing_attempts}.")
                     return 'failed'
                except Exception as e:
                    print(f"   Unexpected error during typing (Attempt {typing_attempts}): {e}. Retrying...")
                    logging.exception(f"Unexpected error during typing attempt {typing_attempts}")
                    if typing_attempts >= max_typing_attempts:
                         print("      Max typing retries reached after error. Failing batch.")
                         return 'failed'
                    time.sleep(random.uniform(1, 2))

            if not text_entered:
                 print("❌ ERROR: Failed to enter text after all attempts.")
                 logging.error("Failed to enter comment text after typing retries.")
                 return 'failed'

            # <<< SPEED CHANGE: Reduced pause before looking for Post button
            pre_post_wait = random.uniform(1.5, 2.5)
            # print(f"   Pausing {pre_post_wait:.1f}s before finding Post button...") # Reduce noise
            time.sleep(pre_post_wait)

            # --- Find and click Post button ---
            post_button_selectors = [
                "//div[@role='button' and text()='Post']",
                "//button[@type='submit' and contains(., 'Post')]",
                "//button[contains(text(), 'Post')]",
                "//div[text()='Post']",
                "//form//button[@type='submit']",
                "//div[contains(@class, 'x1i10hfl')][text()='Post']"
            ]
            post_button_clicked = False
            post_attempt = 0
            max_post_attempts = 2
            while post_attempt < max_post_attempts and not post_button_clicked:
                post_attempt += 1
                for selector in post_button_selectors:
                    try:
                        # Reduced wait for post button
                        post_button = WebDriverWait(self.driver, 6).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        # Keep scroll and brief pause
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", post_button)
                        time.sleep(random.uniform(0.4, 0.8))

                        try:
                            actions = ActionChains(self.driver)
                            actions.move_to_element(post_button).click().perform()
                            print(f"✅ Clicked 'Post' button using selector: {selector}")
                            logging.info(f"Clicked Post button using selector: {selector}")
                            post_button_clicked = True
                            break
                        except (ElementClickInterceptedException, ElementNotInteractableException) as e:
                            # print(f"   Post button click failed for {selector}. Trying JS...") # Reduce noise
                            logging.warning(f"Post button direct click failed for {selector}: {e}. Trying JS.")
                            try:
                                self.driver.execute_script("arguments[0].click();", post_button)
                                print(f"✅ Clicked 'Post' button using JS selector: {selector}")
                                logging.info(f"Clicked Post button using JS selector: {selector}")
                                post_button_clicked = True
                                break
                            except Exception as js_e:
                                # print(f"   JS click for Post button also failed for {selector}: {js_e}") # Reduce noise
                                logging.warning(f"JS click for Post button failed for {selector}: {js_e}")
                                continue
                        except StaleElementReferenceException:
                             print(f"   Stale element reference for Post button {selector} during click. Retrying find...")
                             logging.warning(f"Stale Post button {selector} during click.")
                             break # Break inner selector loop, retry outer post button find loop
                        except Exception as click_e:
                             print(f"   Unexpected error clicking Post button {selector}: {click_e}")
                             logging.warning(f"Unexpected error clicking Post button {selector}: {click_e}")
                             continue

                    except (TimeoutException, NoSuchElementException):
                        pass
                    except StaleElementReferenceException:
                         print(f"   Stale element reference while finding Post button {selector}. Retrying find...")
                         logging.warning(f"Stale Post button while finding {selector}.")
                         break # Break inner selector loop, retry outer post button find loop
                    except Exception as find_e:
                         print(f"   Error finding/interacting with Post button selector {selector}: {find_e}")
                         logging.warning(f"Error with Post button selector {selector}: {find_e}")

                if post_button_clicked:
                    break
                if post_attempt < max_post_attempts and not post_button_clicked:
                     # print(f"   Post button not clicked in attempt {post_attempt}. Retrying search...") # Reduce noise
                     time.sleep(0.8) # Shorter retry pause

            if not post_button_clicked:
                print("❌ ERROR: Could not find or click the 'Post' button after retries.")
                logging.error("Failed to find or click Post button after retries.")
                if self.check_for_rate_limiting():
                     return 'rate_limited'
                return 'failed'

            # <<< SPEED CHANGE: Significantly reduced pause AFTER posting comment
            # This is the riskiest change. Monitor closely for errors or rate limiting.
            post_wait = random.uniform(4.5, 7.0) # Reduced from 8-13 seconds
            print(f"   Comment posted potentially. Waiting {post_wait:.1f} seconds...")
            time.sleep(post_wait)

            # Check rate limiting *after* the shorter wait
            if self.check_for_rate_limiting():
                 print("   Rate limiting detected shortly after posting (faster check).")
                 return 'rate_limited'

            print(f"Comment sequence for batch likely successful.") # Keep success message concise
            logging.info(f"Comment posted successfully: {' '.join(mentions_batch)}")
            return 'success'

        except StaleElementReferenceException as e:
             print(f"❌ STALE ELEMENT ERROR occurred unexpectedly in comment_with_mentions: {e}")
             logging.exception("StaleElementReferenceException at comment_with_mentions level.")
             return 'failed'
        except Exception as e:
            print(f"❌ UNEXPECTED ERROR during comment_with_mentions: {str(e)}")
            logging.exception("Unexpected error during comment_with_mentions")
            if self.check_for_rate_limiting():
                return 'rate_limited'
            return 'failed'

    # --- countdown_sleep (identical) ---
    def countdown_sleep(self, total_seconds):
        """
        Sleep with countdown notifications at exact minute marks
        """
        total_seconds_int = int(total_seconds)
        if total_seconds_int <= 0:
            return

        initial_minutes = total_seconds_int // 60
        initial_seconds = total_seconds_int % 60

        time_display = f"{initial_minutes} min {initial_seconds} sec" if initial_minutes > 0 else f"{initial_seconds} sec"
        print(f"\n⏳ Waiting for {time_display} ({total_seconds_int}s) until next comment...")
        logging.info(f"Starting countdown: {time_display} ({total_seconds_int}s)")

        start_time = time.time()
        minute_thresholds = sorted([i * 60 for i in range(1, initial_minutes + 1)], reverse=True)
        notified_thresholds = set()

        while time.time() < start_time + total_seconds:
            remaining_exact = (start_time + total_seconds) - time.time()

            # Check minute thresholds
            for threshold in minute_thresholds:
                 if remaining_exact <= threshold and threshold not in notified_thresholds:
                    minutes_left = threshold // 60
                    print(f"   ⏰ Approx {minutes_left} {'minute' if minutes_left == 1 else 'minutes'} remaining ({threshold}s)...")
                    logging.info(f"Countdown: Approx {minutes_left} min remaining.")
                    notified_thresholds.add(threshold)
                    break

            time.sleep(1)


    # --- run_comment_sequence (identical logic, relies on faster comment_with_mentions) ---
    def run_comment_sequence(self, mentions_file, number_of_tags=1, time_delay=450, loop_forever=True):
        """
        Run the comment sequence using mentions from the file
        """
        cycle_count = 0
        all_mentions = []
        next_start_position = 0
        max_consecutive_failures = 3
        consecutive_failures = 0
        rate_limit_pause_duration = 1800 # 30 minutes
        failure_pause_duration = 900 # 15 minutes

        while True:
            if not all_mentions:
                all_mentions = self.load_mentions(mentions_file)
                if not all_mentions:
                    print("❌ ERROR: No mentions loaded or file empty. Cannot continue.")
                    return

            mentions_count = len(all_mentions)
            if mentions_count == 0:
                 print("❌ ERROR: Mentions list is empty after loading. Cannot continue.")
                 return

            cycle_count += 1
            print(f"\n🔄 === Starting Cycle #{cycle_count} ===")
            logging.info(f"Starting Cycle #{cycle_count}. Total mentions: {mentions_count}. Start pos: {next_start_position}.")

            num_batches_in_cycle = (mentions_count + number_of_tags - 1) // number_of_tags
            # print(f"   Cycle will have approx {num_batches_in_cycle} batches.") # Reduce noise

            processed_in_cycle = 0
            current_batch_num = 0

            while processed_in_cycle < mentions_count:
                current_batch_num += 1
                batch = []
                indices_in_batch = []
                for i in range(number_of_tags):
                    current_index = (next_start_position + i) % mentions_count
                    if len(indices_in_batch) < mentions_count and current_index not in indices_in_batch:
                         batch.append(all_mentions[current_index])
                         indices_in_batch.append(current_index)

                if not batch:
                     print("   Warning: Empty batch generated. Ending cycle prematurely.")
                     logging.warning("Empty batch generated, breaking cycle.")
                     break

                mentions_in_this_batch_attempt = len(batch)

                print(f"\n--- Batch {current_batch_num} (Cycle {cycle_count}) ---")
                logging.info(f"Processing Batch {current_batch_num} (Cycle {cycle_count}). Mentions: {batch}")

                result = self.comment_with_mentions(batch)

                if result == 'success':
                    # print(f"✅ Successfully posted batch {current_batch_num}.") # Already printed inside function
                    logging.info(f"Successfully posted batch {current_batch_num}.")
                    consecutive_failures = 0
                    processed_in_cycle += mentions_in_this_batch_attempt
                    next_start_position = (next_start_position + mentions_in_this_batch_attempt) % mentions_count

                    if processed_in_cycle < mentions_count or loop_forever:
                        # Keep main delay logic the same
                        variation = random.uniform(0.8, 1.5)
                        actual_delay = time_delay * variation
                        self.countdown_sleep(actual_delay)
                    # else: # Reduce noise
                        # print("   Last batch of the cycle posted.")

                elif result == 'rate_limited':
                    print(f"⚠️ Rate Limited detected during batch {current_batch_num}. Pausing for {rate_limit_pause_duration / 60:.0f} minutes.")
                    logging.warning(f"Rate limited detected. Pausing for {rate_limit_pause_duration}s.")
                    consecutive_failures += 1
                    self.countdown_sleep(rate_limit_pause_duration)
                    self.refresh_page()

                else: # result == 'failed'
                    print(f"❌ Failed to post batch {current_batch_num}.")
                    logging.error(f"Failed to post batch {current_batch_num}.")
                    consecutive_failures += 1
                    processed_in_cycle += mentions_in_this_batch_attempt
                    next_start_position = (next_start_position + mentions_in_this_batch_attempt) % mentions_count

                    if consecutive_failures >= max_consecutive_failures:
                        print(f"⚠️ {consecutive_failures} consecutive failures reached. Taking a longer break ({failure_pause_duration / 60:.0f} minutes)...")
                        logging.warning(f"{consecutive_failures} consecutive failures. Pausing for {failure_pause_duration}s.")
                        print("   Refreshing page before long break...")
                        self.refresh_page()
                        self.countdown_sleep(failure_pause_duration)
                        consecutive_failures = 0
                    else:
                        # Keep failure pause the same
                        short_failure_pause = random.uniform(45, 75)
                        print(f"   Waiting {short_failure_pause:.0f} seconds before next batch...")
                        time.sleep(short_failure_pause)

                if mentions_in_this_batch_attempt == 0:
                    print("Error: Batch processing yielded zero mentions. Breaking cycle.")
                    logging.error("Zero mentions processed in a batch, breaking cycle.")
                    processed_in_cycle = mentions_count

            # print(f"\n🎉 Completed Cycle #{cycle_count} processing. Processed ~{processed_in_cycle} mentions.") # Reduce noise
            logging.info(f"Completed Cycle #{cycle_count}. Next start position: {next_start_position}")

            if not loop_forever:
                print("\nLooping is disabled. Stopping after one full cycle.")
                break

            # print(f"   Preparing for next cycle (Cycle #{cycle_count + 1}).") # Reduce noise


# --- __main__ (identical) ---
if __name__ == "__main__":
    # --- Configuration ---
    MENTIONS_FILE = "hashtags.txt"
    NUMBER_OF_TAGS = 2
    TIME_DELAY = 360 # Base delay in seconds (e.g., 360 = 6 minutes) BETWEEN SUCCESSFUL COMMENTS
    LOOP_FOREVER = True
    # ---------------------

    print("============================================================")
    print("📱 Instagram Comment Bot - Enhanced v3 (Faster Waits)")
    print("============================================================")
    print("Configuration:")
    print(f"  Mentions File:   {MENTIONS_FILE}")
    print(f"  Tags per Comment:{NUMBER_OF_TAGS}")
    print(f"  Base Delay:      {TIME_DELAY / 60:.1f} minutes ({TIME_DELAY} seconds)")
    print(f"  Loop Forever:    {LOOP_FOREVER}")
    print("------------------------------------------------------------")
    print("⚠️ IMPORTANT: Reduced internal waits may increase errors or")
    print("   detection risk. Monitor the bot's behavior closely.")
    print("------------------------------------------------------------")
    print("⚠️ IMPORTANT: Before starting:")
    print("1. Close ALL existing Chrome windows/processes.")
    print("2. Open Command Prompt or Terminal.")
    print("3. Run Chrome with remote debugging enabled on port 9222:")
    print('   (Windows Example) "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222')
    print('   (Mac Example)     /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222')
    print('   (Linux Example)   google-chrome --remote-debugging-port=9222')
    print("   (Adjust the path to your Chrome executable if needed)")
    print("4. In the NEW Chrome window that opens, log in to Instagram manually.")
    print("5. Navigate EXACTLY to the single post (e.g., www.instagram.com/p/xxxxxx/) where you want to comment.")
    print("6. Once Chrome is open, logged in, and on the correct post page, come back here.")
    print("------------------------------------------------------------")

    try:
        input("Press Enter when ready to connect to Chrome and start commenting...")
        print("Attempting to initialize bot and connect to Chrome...")

        bot = InstagramBot()

        if bot.driver:
            print("\n✅ Bot initialized successfully. Starting comment sequence...")
            bot.run_comment_sequence(
                mentions_file=MENTIONS_FILE,
                number_of_tags=NUMBER_OF_TAGS,
                time_delay=TIME_DELAY, # Main delay remains the same
                loop_forever=LOOP_FOREVER
            )
        else:
            print("❌ Bot initialization failed. Cannot start commenting.")

    except KeyboardInterrupt:
        print("\n\n🛑 Bot stopped by user (Ctrl+C).")
        logging.info("Bot stopped by user.")
    except WebDriverException as e:
         print(f"\n❌ WebDriver Error occurred: {e}")
         print("   This might happen if the browser was closed or connection lost.")
         logging.exception("WebDriverException during execution.")
    except Exception as e:
        print(f"\n❌ An unexpected error occurred during the run: {str(e)}")
        logging.exception("Unexpected error during run_comment_sequence")
    finally:
        print("\n============================================================")
        print("✅ Bot execution finished or stopped.")
        print("   The Chrome browser session remains open. Please close it manually.")
        print("============================================================")