const dateTime = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' });

/** Show a date from the api in the language and time zone of the user */
export function formatDate(date: string): string {
    return dateTime.format(new Date(date));
}
