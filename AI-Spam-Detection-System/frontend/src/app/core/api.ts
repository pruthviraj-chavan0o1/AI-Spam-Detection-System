
import { Injectable, inject } from '@angular/core';
import {
  HttpClient,
  HttpErrorResponse,
  HttpParams
} from '@angular/common/http';

import { Observable, EMPTY, throwError } from 'rxjs';

import {
  catchError,
  expand,
  map,
  reduce
} from 'rxjs/operators';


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
  private readonly baseUrl = 'http://localhost:5000';


  // ==================================================
  // CHECK BACKEND HEALTH
  // ==================================================

  checkHealth(): Observable<HealthResponse> {

    return this.http
      .get<HealthResponse>(
        `${this.baseUrl}/health`
      )
      .pipe(
        catchError((error: HttpErrorResponse) => {

          console.error(
            'Flask health check failed:',
            error
          );

          return throwError(() => error);

        })
      );
  }


  // ==================================================
  // FETCH GMAIL MESSAGES
  // ==================================================

  getMessages(
    mailbox: string = 'inbox',
    maxResults: number = 100,
    pageToken?: string
  ): Observable<GmailMessagesResponse> {

    let params = new HttpParams()
      .set('mailbox', mailbox)
      .set('maxResults', String(maxResults));

    if (pageToken) {
      params = params.set(
        'pageToken',
        pageToken
      );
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

          console.error(
            'Failed to fetch Gmail messages:',
            error
          );

          return throwError(() => error);

        })
      );
  }


  // ==================================================
  // FETCH ALL GMAIL MESSAGES
  // ==================================================

  getAllMessages(
    mailbox: string = 'all'
  ): Observable<GmailMessage[]> {

    return this.getMessages(
      mailbox,
      100
    ).pipe(

      expand((response: GmailMessagesResponse) => {

        const nextToken = response?.nextPageToken;

        if (nextToken) {
          return this.getMessages(
            mailbox,
            100,
            nextToken
          );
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
        (
          allMessages: GmailMessage[],
          messages: GmailMessage[]
        ) => [
          ...allMessages,
          ...messages
        ],
        []
      ),

      catchError((error: HttpErrorResponse) => {

        console.error(
          'Failed to fetch all Gmail messages:',
          error
        );

        return throwError(() => error);

      })

    );
  }


  // ==================================================
  // GET EMAIL DETAILS
  // ==================================================

  getEmailDetails(
    messageId: string
  ): Observable<GmailMessage> {

    const encodedId = encodeURIComponent(
      messageId
    );

    return this.http
      .get<GmailMessage>(
        `${this.baseUrl}/gmail/messages/${encodedId}`,
        {
          withCredentials: true
        }
      )
      .pipe(
        catchError((error: HttpErrorResponse) => {

          console.error(
            'Failed to fetch email details:',
            error
          );

          return throwError(() => error);

        })
      );
  }


  // ==================================================
  // CONNECT GMAIL USING GOOGLE OAUTH
  // ==================================================

  connectGmail(): Observable<any> {

    return this.http.get<any>(
      `${this.baseUrl}/api/gmail/connect`,
      {
        withCredentials: true
      }
    );
  }


  // ==================================================
  // GET GMAIL CONNECTION STATUS
  // ==================================================

  getGmailStatus(): Observable<any> {

    return this.http.get<any>(
      `${this.baseUrl}/api/gmail/status`,
      {
        withCredentials: true
      }
    );
  }


  // ==================================================
  // GET BACKEND URL
  // ==================================================

  getBaseUrl(): string {

    return this.baseUrl;

  }

}
