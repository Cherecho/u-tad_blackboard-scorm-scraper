import logging
import sys

from playwright.sync_api import sync_playwright

from scraper.config import get_config
from scraper.extractors.course import extract_course
from scraper.output import write_course
from scraper.setup import run_setup_wizard

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def main() -> None:
    run_setup_wizard()
    settings = get_config()

    if not settings.base_url:
        logger.error('Base URL is not set.')
        sys.exit(1)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={'width': settings.viewport_width, 'height': settings.viewport_height},
            screen={'width': settings.viewport_width, 'height': settings.viewport_height},
        )
        page = context.new_page()
        page.goto(settings.base_url)

        logger.info('Log in to Blackboard and navigate to your course materials.')

        while True:
            print('\n' + '=' * 60)
            user_input = input('Press ENTER when you are ready to open a SCORM popup (or type "q" to quit): ').strip().lower()
            if user_input in ('q', 'quit', 'exit'):
                logger.info('Exiting SCORM scraper loop. Goodbye!')
                break

            logger.info('Now listening for the SCORM popup. Please click on the SCORM content in Blackboard to open it...')
            try:
                # Expect the popup to open within a reasonable timeout
                with page.expect_popup(timeout=60000) as popup_info:
                    input('Press ENTER in this terminal once the SCORM popup window has opened.')
                scorm_page = popup_info.value
            except Exception as e:
                logger.error('Failed to capture the SCORM popup (timeout or canceled): %s', e)
                logger.info('Returning to main loop to try again.')
                continue

            try:
                scorm_page.set_viewport_size({'width': settings.viewport_width, 'height': settings.viewport_height})
                scorm_page.wait_for_load_state()

                logger.info('Extracting course content from the SCORM popup...')
                course = extract_course(scorm_page)
                write_course(
                    course,
                    settings.output_path,
                    output_formats=settings.output_formats,
                    pdf_theme=settings.pdf_theme,
                )
                logger.info('Extraction and writing completed successfully for course: "%s"!', course.title)
            except Exception as e:
                logger.error('An error occurred during extraction: %s', e)
            finally:
                try:
                    logger.info('Closing the SCORM popup window...')
                    scorm_page.close()
                except Exception:
                    pass


if __name__ == '__main__':
    main()
