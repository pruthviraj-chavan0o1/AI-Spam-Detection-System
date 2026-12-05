import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Observable, EMPTY, throwError } from 'rxjs';
import { catchError, expand, map, reduce } from 'rxjs/operators';

export interface HealthResponse {
  status: string;
  model_loaded: boolean;
}

export interface GmailMessage {
  id: string;
  threadId?: string;
  subject?: string;
  sender?: string;
  from?: string;
  date?: string;
  snippet?: string;
  body?: string;
  is_spam?: boolean;
  spam?: boolean;
  confidence?: number;
  [key: string]: any;
}

export interface GmailMessagesResponse {
  messages: GmailMessage[];
  nextPageToken?: string;
  resultSizeEstimate?: number;
  [key: string]: any;
}

@Injectable({
  providedIn: 'root'
})
export class Api {
  private readonly http = inject(HttpClient);

  // Flask backend URL
  private readonly baseUrl = 'http://127.0.0.1:5000';

  /**
   * Check whether Flask is available.
   */
  checkHealth(): Observable<HealthResponse> {
    return this.http
      .get<HealthResponse>(`${this.baseUrl}/health`)
      .pipe(
        catchError((error: HttpErrorResponse) => {
          console.error('Flask health check failed:', {
            status: error.status,
            statusText: error.statusText,
            message: error.message,
            url: error.url,
            error: error.error
          });

          return throwError(() => error);
        })
      );
  }

  /**
   * Fetch one page of Gmail messages.
   * The backend must support the mailbox and pagination parameters.
   */
  getMessages(
    mailbox: string = 'inbox',
    maxResults: number = 100,
    pageToken?: string
  ): Observable<GmailMessagesResponse> {
    let params = new HttpParams()
      .set('mailbox', mailbox)
      .set('maxResults', String(maxResults));

    if (pageToken) {
      params = params.set('pageToken', pageToken);
    }

    return this.http
      .get<GmailMessagesResponse>(
        `${this.baseUrl}/gmail/messages`,
        {
          params,
          withCredentials: true
        }
      )
      .pipe(
        catchError((error: HttpErrorResponse) => {
          console.error('Failed to fetch Gmail messages:', error);
          return throwError(() => error);
        })
      );
  }

  /**
   * Fetch all pages for a mailbox.
   * The backend must return messages and nextPageToken.
   */
  getAllMessages(
    mailbox: string = 'all'
  ): Observable<GmailMessage[]> {
    return this.getMessages(mailbox, 100).pipe(
      expand((response: GmailMessagesResponse) => {
        const nextToken = response?.nextPageToken;

        if (nextToken) {
          return this.getMessages(mailbox, 100, nextToken);
        }

        return EMPTY;
      }),
      map((response: GmailMessagesResponse) => {
        if (Array.isArray(response)) {
          return response as unknown as GmailMessage[];
        }

        return Array.isArray(response?.messages)
          ? response.messages
          : [];
      }),
      reduce(
        (allMessages: GmailMessage[], messages: GmailMessage[]) => [
          ...allMessages,
          ...messages
        ],
        []
      ),
      catchError((error: HttpErrorResponse) => {
        console.error('Failed to fetch all Gmail messages:', error);
        return throwError(() => error);
      })
    );
  }

  /**
   * Get one email's details.
   * The Flask backend must reject access to blocked spam emails.
   */
  getEmailDetails(messageId: string): Observable<GmailMessage> {
    const encodedId = encodeURIComponent(messageId);

    return this.http
      .get<GmailMessage>(
        `${this.baseUrl}/gmail/messages/${encodedId}`,
        {
          withCredentials: true
        }
      )
      .pipe(
        catchError((error: HttpErrorResponse) => {
          console.error('Failed to fetch email details:', {
            messageId,
            status: error.status,
            message: error.message,
            error: error.error
          });

          return throwError(() => error);
        })
      );
  }

  /**
   * Redirect to the Flask Google OAuth endpoint.
   */
  connectGmail(): void {
    window.location.href = `${this.baseUrl}/auth/google`;
  }

  /**
   * Return the backend base URL for diagnostic purposes.
   */
  getBaseUrl(): string {
    return this.baseUrl;
  }
}
